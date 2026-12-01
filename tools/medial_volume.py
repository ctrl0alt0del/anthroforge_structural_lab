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
def contains(p, a, u, v, uu, vv, uv):
    delta = p - a
    base = power(delta, delta)
    s, t = power(delta, u), power(delta, v)
    if min(edge_minimum(base, uu, s), edge_minimum(base, vv, t)) <= 0:
        return True
    if edge_minimum(base + uu - 2*s, uu+vv-2*uv, t-s-uv+uu) <= 0:
        return True
    det = uu*vv - uv*uv
    if uu <= 0 or det <= 0:
        return False
    x, y = (vv*s-uv*t)/det, (uu*t-uv*s)/det
    return x >= 0 and y >= 0 and x+y <= 1 and base-x*s-y*t <= 0


@njit(cache=True)
def stamp(mask, balls, indices):
    simplex = balls[indices]
    a, b, c = simplex
    u, v = b-a, c-a
    uu, vv, uv = power(u,u), power(v,v), power(u,v)
    lo = np.maximum(0, np.ceil(bounds(simplex, -1)).astype(np.int64))
    hi = np.minimum(np.array(mask.shape)-1, np.floor(bounds(simplex, 1)).astype(np.int64))
    p = np.zeros(4)
    for i in range(lo[0], hi[0]+1):
        for j in range(lo[1], hi[1]+1):
            for k in range(lo[2], hi[2]+1):
                if not mask[i,j,k]:
                    p[0], p[1], p[2] = i,j,k
                    mask[i,j,k] = contains(p,a,u,v,uu,vv,uv)


@njit(cache=True)
def bounds(simplex, sign):
    xyz = simplex[:, :3] + sign*simplex[:, 3:4]
    return np.array([sign*np.max(sign*xyz[:,k]) for k in range(3)])


@njit(cache=True)
def fill(mask, balls, simplices):
    for indices in simplices:
        stamp(mask, balls, indices)


def voxelize(shape, balls, triangles, edges, isolated):
    mask = np.zeros(shape, dtype=np.bool_)
    segments = np.column_stack((edges, edges[:, 1]))
    points = np.repeat(isolated[:, None], 3, axis=1)
    for simplices in (triangles, segments, points):
        fill(mask, balls, simplices)
    return mask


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
