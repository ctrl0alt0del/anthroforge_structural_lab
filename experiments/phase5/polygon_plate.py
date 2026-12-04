"""Fit one curved n-gon plate with a quadratic radial profile and interpolated medial radii."""
import numpy as np
from scipy.spatial import ConvexHull
from cgal_loft.loft import strip
from inputs import principal
from phase0 import mesh


def corners(uv, count):
    hull = ConvexHull(uv).vertices
    ids = [0, int(np.linalg.norm(uv[hull]-uv[hull[0]],axis=1).argmax())]
    while len(ids) < min(count, len(hull)):
        errors = []
        for i,j in zip(sorted(ids),np.roll(sorted(ids),-1)):
            arc = np.arange(i+1,j if j>i else j+len(hull)) % len(hull)
            chord = uv[hull[j]]-uv[hull[i]]
            d = uv[hull[arc]]-uv[hull[i]]
            dist = np.linalg.norm(d-np.clip(d@chord/(chord@chord),0,1)[:,None]*chord,axis=1)
            errors.extend(zip(dist,arc))
        ids.append(int(max(errors)[1]))
    return hull[sorted(ids)]


def basis(uv):
    x,y = uv.T
    return np.column_stack((np.ones(len(uv)), x,y,x*x,x*y,y*y))


def quadratic_field(surface, local, radii):
    xyz,faces = surface.vertices,surface.faces
    mass = np.sqrt(np.bincount(faces.ravel(),np.repeat(surface.area_faces/3,3),minlength=len(xyz)))
    return np.linalg.lstsq(basis(local[:,:2])*mass[:,None],np.column_stack((local[:,2],radii))*mass[:,None],rcond=None)[0]


def fitted_controls(medial, count):
    surface = mesh(*medial[:2])
    origin,_,axes = principal(surface,np.arange(len(surface.faces)))
    local = (surface.vertices-origin) @ axes
    coefficients = quadratic_field(surface,local,medial[-1])
    uv = local[corners(local[:,:2],count),:2]
    center = uv.mean(0)
    samples = np.vstack((uv, (uv+center)/2,center))
    height,radius = (basis(samples)@coefficients).T
    controls = np.column_stack((np.column_stack((samples,height))@axes.T+origin,radius))
    n = len(uv)
    controls[n:2*n] = 2*controls[n:2*n] - (controls[:n]+controls[-1])/2
    controls[:,3] = np.maximum(controls[:,3],0.)
    return controls,axes[:,2],n


def radial_weights(n, levels):
    rows = []
    for t in np.arange(levels)/levels:
        for i in range(n):
            w = ((i,(1-t)**2), (i+n,2*t*(1-t)), (2*n,t*t))
            rows.append([[k,float(x)] for k,x in w if x>0])
    return rows + [[[2*n,1.]]]


def polygon_fit(medial, count):
    controls, normal, n = fitted_controls(medial,count)
    levels = 5
    rings = np.arange(n*levels).reshape(levels,n)
    faces = [strip(a,b) for a,b in zip(rings,rings[1:])]
    faces.append(np.column_stack((rings[-1],np.roll(rings[-1],-1),np.full(n,n*levels))))
    tris = np.vstack(faces)
    return dict(kind="plate", controls=controls.tolist(), normal=normal.tolist(),roles=["Rim"]*n+["Bend"]*n+["Interior"],
                weights=radial_weights(n,levels),faces=tris.tolist(),panels=[list(range(len(tris)))],free=[],sites=[])
