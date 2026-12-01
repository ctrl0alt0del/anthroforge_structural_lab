"""Source-aligned display meshes and exact medial membership samples in a local plane."""
import base64
from functools import lru_cache

from model import adjusted, metrics, np, owners, radius_delta, result, specimen
from guidance import brush_radius
from phase1_extract import signed_distance
from phase1_fidelity import grid
from phase2_gates import probe_all
from phase2_scores import simplices
from medial_volume import surface_from_mask, voxelize
from scipy.spatial import cKDTree
from skimage.measure import find_contours


def encoded(data, dtype):
    return base64.b64encode(np.asarray(data,dtype=dtype).tobytes()).decode("ascii")


def geometry(case, vertices, faces, edges=(), isolated=()):
    points = (vertices @ case.basis-case.center)/case.scale
    return dict(p=encoded(points,"<f4"),f=encoded(faces,"<u4"),e=encoded(edges,"<u4"),i=encoded(isolated,"<u4"))


def solid(case, model):
    vertices,faces,edges,isolated,radii = model
    balls = np.column_stack((vertices,radii))
    origin,pitch,shape = grid(case.surface,balls,128)
    balls[:,:3] -= origin
    mask = voxelize(shape,balls/pitch,faces,edges,isolated)
    surface = surface_from_mask(mask,origin,pitch)
    return geometry(case,surface.vertices,surface.faces)


def highlights(key, recipe, model):
    case = specimen(key)
    ids = cKDTree(case.model[0]).query(model[0])[1]
    selected = set()
    for action,stroke,_ in recipe[1]:
        if action=="keep":
            selected.update(owners(key,stroke))
    changed = np.flatnonzero(model[-1]<case.model[-1][ids]-1e-10)
    kept = np.flatnonzero(np.isin(ids,list(selected)))
    return dict(smooth=encoded(changed,"<u4"),keep=encoded(kept,"<u4"),changed=len(changed),protected=len(kept))


@lru_cache(maxsize=16)
def view(key, spec):
    case = specimen(key)
    model,_,report,check = result(key,spec)
    return dict(sheet=geometry(case,*model[:4]),solid=solid(case,model),metrics=metrics(model,report,check),
                marks=highlights(key,spec,model))


@lru_cache(maxsize=3)
def inputs(key):
    case = specimen(key)
    return dict(source=geometry(case,case.surface.vertices,case.surface.faces),hint=case.hint,
                original=view(key,(100,())),signature=case.original["sha256"])


def contour(mask):
    curves = find_contours(mask.reshape(65,145).astype(float),.5)
    return [np.round(c[:,::-1],2).tolist() for c in curves if len(c)>1]


@lru_cache(maxsize=32)
def plane(key, vertex):
    case = specimen(key)
    normal = case.surface.vertex_normals[vertex]
    axis = next(a for a in case.basis.T if abs(a@normal)<.85)
    across = axis-normal*(axis@normal)
    radius = brush_radius(case.surface)
    x,y = np.meshgrid(np.linspace(-1,1,145),np.linspace(.32,-.56,65))
    points = case.surface.vertices[vertex]+radius*(x.ravel()[:,None]*across/np.linalg.norm(across)+y.ravel()[:,None]*normal)
    return points,contour(signed_distance(case.surface)(points)<=0)


def material(model, points):
    balls = np.column_stack((model[0],model[-1]))
    cells = simplices(model)
    sites = balls[cells]
    low = (sites[:,:,:3]-sites[:,:,3:]).min(axis=1)
    high = (sites[:,:,:3]+sites[:,:,3:]).max(axis=1)
    near = np.all((low<=points.max(0)) & (high>=points.min(0)),axis=1)
    query = np.column_stack((points,np.zeros(len(points))))
    return contour(probe_all(query,balls,cells[near]))


def depth_curves(key, spec, vertex, model, points):
    from guarded import GuardedComplex
    base,anchors = adjusted(key,spec[1][:-1])
    delta = radius_delta(key,vertex)[0].copy()
    if anchors:
        delta[list(GuardedComplex(specimen(key).model,anchors).locked)] = 0
    ids = cKDTree(base[0]).query(model[0])[1]
    original = specimen(key).model[-1]
    return [material((*model[:-1],np.minimum(base[-1],original-delta*d/10)[ids]),points) for d in range(11)]


def section(key, baseline, draft, vertex, sweep):
    if vertex is None:
        return None
    points,source = plane(key,vertex)
    model = result(key,draft)[0]
    curves = depth_curves(key,draft,vertex,model,points) if sweep else None
    return dict(source=source,applied=material(result(key,baseline)[0],points),preview=material(model,points),depths=curves)
