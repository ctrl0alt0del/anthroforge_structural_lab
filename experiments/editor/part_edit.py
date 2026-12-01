"""Transfer a selected surface part to its medial support, guarded at the attachment."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.ndimage import label
from scipy.spatial import cKDTree

from display import encoded, geometry
from features import connected_region, network, peel
from model import specimen
from pruning import lattice_mask, reference, save_subset, shape, skin, subset, validate
from medial_volume import surface_from_mask
from surface_parts import parts, pick


def attachment(case, patch, faces):
    mesh = case.surface
    adj = mesh.face_adjacency
    edges = mesh.face_adjacency_edges[faces[adj[:,0]]!=faces[adj[:,1]]]
    rim = mesh.vertices[np.unique(edges)]
    centre = rim.mean(0)
    normal = np.linalg.svd(rim-centre,full_matrices=False)[2][-1]
    normal *= np.sign((mesh.vertices[patch].mean(0)-centre)@normal)
    sites = case.model[0]
    members = patch[cKDTree(mesh.vertices).query(sites)[1]]
    return members,(sites-centre)@normal


def support(model, graph, members, heights, inset):
    allowed = members & (heights>inset)
    if not allowed.any():
        raise ValueError("This attachment has no separable medial support.")
    tip = np.argmax(np.where(allowed,heights,-np.inf))
    region = connected_region(graph,allowed,tip)
    removed = peel(model,sorted(region,key=lambda i:-heights[i]))
    if len(removed)<.9*members.sum():
        raise ValueError("The cut would leave too much of the selected protrusion.")
    return removed


def evaluate(key, removed, inset):
    case = specimen(key)
    model = subset(case.model,removed)
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"feature.ma"
        save_subset(path,case.ma,set(removed),model)
        stats = validate(key,model,path)
        native = path.read_bytes()
    lattice,original = reference(key)
    mask = lattice_mask(model,lattice)
    lost = original & ~mask
    if (mask & ~original).any() or label(lost,np.ones((3,3,3)))[1]!=1:
        raise ValueError("Removing this support would change disconnected areas of the solid.")
    return native,mask,dict(removed=len(removed),fraction=float(lost.sum()/original.sum()),inset=inset,**stats)


@lru_cache(maxsize=24)
def edit(key, index):
    case = specimen(key)
    _,vertices,faces = parts(key)[index]
    members,heights = attachment(case,vertices,faces)
    graph = network(case.model)
    pitch = reference(key)[0][1]
    for inset in (0,1,2):
        try:
            removed = support(case.model,graph,members,heights,inset*pitch)
            return evaluate(key,removed,inset)
        except ValueError as exc:
            reason = str(exc)
    raise ValueError("Surface selected. A single attachment cut failed the removal checks. "+reason)


def source_data(key):
    case = specimen(key)
    source = geometry(case,case.surface.vertices,case.surface.faces)
    return dict(source=source,original=shape(key,())[1]["solid"],basis=case.basis.tolist(),
                sourceHash=source_hash(key))


@lru_cache(maxsize=10)
def source_hash(key):
    from hashlib import sha256
    return sha256(specimen(key).path.read_bytes()).hexdigest()


def picked_data(key, vertex):
    index = pick(key,vertex)
    faces = parts(key)[index][2]
    surface = specimen(key).surface
    return dict(triangles=encoded(surface.faces[faces],"<u4"),count=int(faces.sum()),
                area=float(surface.area_faces[faces].sum()/surface.area))


def part_operation(route, key, data):
    if route=="/api/part-input":
        return source_data(key)
    vertex = data.get("vertex")
    if route=="/api/part-pick":
        return picked_data(key,vertex)
    native,mask,stats = edit(key,pick(key,vertex))
    lattice,_ = reference(key)
    if route=="/api/part-preview":
        return dict(solid=skin(specimen(key),lattice,mask),stats=stats)
    return export_part(native,mask,lattice,data.get("format"))


def export_part(native, mask, lattice, kind):
    if kind=="ma":
        return "application/octet-stream",native
    if kind=="obj":
        solid = surface_from_mask(mask,*lattice[:2])
        return "text/plain",solid.export(file_type="obj").encode()
    raise ValueError("Choose MA or OBJ format.")
