"""Voxelize the union of linearly interpolated balls on a medial simplicial complex."""
import numpy as np
from numba import njit
from skimage.measure import marching_cubes
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from phase0 import mesh, to_vtk


@njit(cache=True)
def power(a, b):
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2] - a[3]*b[3]


@njit(cache=True)
def edge_minimum(base, curvature, slope):
    if curvature <= 0:
        return min(base, base + curvature - 2*slope)
    t = min(1., max(0., slope / curvature))
    return base + t*(t*curvature - 2*slope)


@njit(cache=True)
def minimum_power(p, a, u, v, uu, vv, uv):
    delta = p - a
    base = power(delta, delta)
    s, t = power(delta, u), power(delta, v)
    rim = min(edge_minimum(base, uu, s), edge_minimum(base, vv, t),
              edge_minimum(base + uu - 2*s, uu+vv-2*uv, t-s-uv+uu))
    det = uu*vv - uv*uv
    if uu <= 0 or det <= 0:
        return rim
    x, y = (vv*s-uv*t)/det, (uu*t-uv*s)/det
    return min(rim, base-x*s-y*t) if x >= 0 and y >= 0 and x+y <= 1 else rim


@njit(cache=True)
def contains(p, a, u, v, uu, vv, uv):
    return minimum_power(p, a, u, v, uu, vv, uv) <= 0


@njit(cache=True)
def sample_box(values, lo, hi, a, u, v, continuous):
    uu, vv, uv = power(u,u), power(v,v), power(u,v)
    p = np.zeros(4)
    for i in range(lo[0], hi[0]+1):
        for j in range(lo[1], hi[1]+1):
            for k in range(lo[2], hi[2]+1):
                p[0], p[1], p[2] = i,j,k
                if continuous:
                    values[i,j,k] = min(values[i,j,k], minimum_power(p,a,u,v,uu,vv,uv))
                elif not values[i,j,k]:
                    values[i,j,k] = contains(p,a,u,v,uu,vv,uv)


@njit(cache=True)
def stamp(values, balls, indices, continuous=False):
    simplex = balls[indices]
    a, b, c = simplex
    pad = 1 if continuous else 0
    lo = np.maximum(0, np.ceil(bounds(simplex, -1)).astype(np.int64) - pad)
    hi = np.minimum(np.array(values.shape)-1, np.floor(bounds(simplex, 1)).astype(np.int64) + pad)
    sample_box(values, lo, hi, a, b-a, c-a, continuous)


@njit(cache=True)
def bounds(simplex, sign):
    xyz = simplex[:, :3] + sign*simplex[:, 3:4]
    return np.array([sign*np.max(sign*xyz[:,k]) for k in range(3)])


@njit(cache=True)
def fill(mask, balls, simplices, continuous=False):
    for indices in simplices:
        stamp(mask, balls, indices, continuous)


def voxelize(shape, balls, triangles, edges, isolated, continuous=False):
    mask = np.full(shape, np.finfo(np.float32).max, np.float32) if continuous else np.zeros(shape, dtype=np.bool_)
    segments = np.column_stack((edges, edges[:, 1]))
    points = np.repeat(isolated[:, None], 3, axis=1)
    for simplices in (triangles, segments, points):
        fill(mask, balls, simplices, continuous)
    return mask


def surface_from_medial(model, frame):
    _, basis, _, origin, pitch, shape = frame
    points, faces, edges, isolated, radii = model
    balls = np.column_stack((points @ basis - origin, radii)) / pitch
    field = voxelize(shape, balls, faces, edges, isolated, continuous=True)
    vertices, triangles, _, _ = marching_cubes(field, level=0., allow_degenerate=False)
    return mesh((origin + pitch * vertices) @ basis.T, triangles)


def reference_mask(surface, origin, pitch, shape):
    stencil = vtk.vtkPolyDataToImageStencil()
    stencil.SetInputData(to_vtk(surface))
    stencil.SetOutputOrigin(*origin)
    stencil.SetOutputSpacing(pitch, pitch, pitch)
    stencil.SetOutputWholeExtent(0,shape[0]-1,0,shape[1]-1,0,shape[2]-1)
    image = vtk.vtkImageStencilToImage()
    image.SetInputConnection(stencil.GetOutputPort())
    image.SetInsideValue(1)
    image.SetOutsideValue(0)
    image.SetOutputScalarTypeToUnsignedChar()
    image.Update()
    values = vtk_to_numpy(image.GetOutput().GetPointData().GetScalars())
    return values.reshape(shape, order="F").astype(bool)


def surface_from_mask(mask, origin, pitch):
    vertices, faces, _, _ = marching_cubes(mask.astype(np.float32), level=.5)
    return mesh(origin + pitch*vertices, faces)
