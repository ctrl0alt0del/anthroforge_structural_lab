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
from dimension_review import selection_context
from pruning import lattice_mask, reference, save_subset, shape, skin, subset, validate
from medial_volume import surface_from_mask
from surface_parts import parts, single_boundary
from selection_control import Settings, resolve, rim_vertices, settings
from relief import capped_surface, relief


def attachment(case, patch, faces):
    mesh = case.surface
    rim = mesh.vertices[rim_vertices(mesh,faces)]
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
    return native,mask,dict(removed=len(removed),removed_indices=sorted(map(int,removed)),
                            fraction=float(lost.sum()/original.sum()),inset=inset,**stats)


@lru_cache(maxsize=24)
def edit(key, index):
    case = specimen(key)
    _,vertices,faces = parts(key)[index]
    members,heights = attachment(case,vertices,faces)
    return checked_cut(key,members,heights)


def checked_cut(key, members, heights):
    case = specimen(key)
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


def picked_data(key, vertex, options=Settings("part")):
    patch = resolve(key,vertex,options)
    surface = specimen(key).surface
    return dict(triangles=encoded(surface.faces[patch.faces],"<u4"),count=int(patch.faces.sum()),
                method=patch.method,area=float(surface.area_faces[patch.faces].sum()/surface.area),
                classification=selection_context(key,source_hash(key),patch.faces))


@lru_cache(maxsize=16)
def extended_cut(key, vertex, options):
    case = specimen(key)
    patch = resolve(key,vertex,options)
    if not single_boundary(case.surface,patch.faces):
        raise ValueError("Surface selected. This region needs more than one attachment cut.")
    sites = case.model[0]
    members,planar = attachment(case,patch.vertices,patch.faces)
    try:
        return checked_cut(key,members,planar)
    except ValueError:
        rim = case.surface.vertices[rim_vertices(case.surface,patch.faces)]
        return checked_cut(key,members,cKDTree(rim).query(sites)[0])


@lru_cache(maxsize=12)
def relief_edit(key, vertex, options):
    case = specimen(key)
    region = resolve(key,vertex,options)
    target,count = capped_surface(case.surface,relief(key,vertex,options.scale),region.vertices)
    stats = dict(changed=count,fraction=float(1-target.volume/case.surface.volume))
    return target,stats


def relief_response(route, key, vertex, options, kind):
    target,stats = relief_edit(key,vertex,options)
    if route=="/api/part-preview":
        return dict(solid=geometry(specimen(key),target.vertices,target.faces),stats=stats,method="relief")
    if kind!="obj":
        raise ValueError("A surface relief edit exports the edited source surface as OBJ.")
    return "text/plain",target.export(file_type="obj").encode()


def part_operation(route, key, data):
    if route=="/api/part-input":
        return source_data(key)
    vertex = data.get("vertex")
    options = settings(data.get("settings",{"mode":"part"}))
    if route=="/api/part-pick":
        return picked_data(key,vertex,options)
    patch = resolve(key,vertex,options)
    if patch.method=="relief":
        return relief_response(route,key,vertex,options,data.get("format"))
    native,mask,stats = extended_cut(key,vertex,options) if options.reach else edit(key,patch.index)
    lattice,_ = reference(key)
    if route=="/api/part-preview":
        return dict(solid=skin(specimen(key),lattice,mask),stats=stats,method="part")
    return export_part(native,mask,lattice,data.get("format"))


def export_part(native, mask, lattice, kind):
    if kind=="ma":
        return "application/octet-stream",native
    if kind=="obj":
        solid = surface_from_mask(mask,*lattice[:2])
        return "text/plain",solid.export(file_type="obj").encode()
    raise ValueError("Choose MA or OBJ format.")
