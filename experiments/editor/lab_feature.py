"""Select source patches and pass the exact selected mask through the feature edit guards."""
from functools import lru_cache

import numpy as np
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from lab_data import outward, study
from acromion import connected, patch_graph, seeded_unions
from display import encoded
from model import specimen
from part_edit import attachment, checked_cut, edit, extended_cut, reference, relief_edit, source_hash
from phase0 import mesh
from medial_volume import surface_from_mask
from selection_control import Patch, resolve, rim_vertices, settings
from surface_parts import single_boundary, surface_network

MASKS = ("guided","patch","neck","region")


def criteria(name, data):
    surface = study(name)[1]
    point,mode = data["vertex"],data["mode"]
    if type(point)!=int or not 0<=point<len(surface.vertices):
        raise ValueError("Pick a point on the original surface.")
    if mode not in (*MASKS,"auto","part","relief"):
        raise ValueError("Unknown feature selection method.")
    options = settings(dict(mode="part" if mode in MASKS else mode,scale=data["scale"],reach=data["reach"]))
    return name,point,mode,options


@lru_cache(maxsize=32)
def neck_labels(name, start, guided=False):
    _,surface,_,fields,_ = study(name)
    labels = fields["segments"]
    graph = patch_graph(surface,labels)
    areas = np.bincount(labels,weights=surface.area_faces)
    choices = [m for m in seeded_unions(start,areas,graph) if areas[m].sum()<=surface.area/2 and connected(~m,graph)]
    if not choices:
        raise ValueError("No connected short-attachment candidate includes this patch. Try the native patch.")
    cost = graph
    if guided:
        regions = np.array([fields["region"][np.flatnonzero(labels==i)[0]] for i in range(len(areas))])
        cost = graph * (1 + (regions[:, None] == regions))
    return min(choices,key=lambda m:cost[np.ix_(m,~m)].sum()**2/areas[m].sum())


def base_mask(name, point, mode):
    _,surface,_,fields,_ = study(name)
    labels = fields["segments"]
    incident = surface.vertex_faces[point]
    incident = incident[incident>=0]
    start = np.bincount(labels[incident],weights=surface.area_faces[incident]).argmax()
    if mode in ("neck","guided"):
        return neck_labels(name,start,mode=="guided")[labels]
    if mode=="region":
        return fields["region"]==fields["region"][np.flatnonzero(labels==start)[0]]
    return labels==start


def adjust_mask(surface, mask, reach):
    members = np.zeros(len(surface.vertices),bool)
    members[surface.faces[mask].ravel()] = True
    if not reach:
        return members,mask
    rim = rim_vertices(surface,mask)
    if not len(rim):
        raise ValueError("This region has no boundary to offset.")
    distance = dijkstra(surface_network(surface),indices=rim,min_only=True,directed=False)
    signed = np.where(members,-distance,distance)*100/np.linalg.norm(surface.extents)
    return signed<=reach,signed[surface.faces].mean(axis=1)<=reach


@lru_cache(maxsize=24)
def selection(name, point, mode, options):
    _,surface,_,_,_ = study(name)
    if mode not in MASKS:
        check_edit_source(name)
        return resolve(name,point,options)
    vertices,faces = adjust_mask(surface,base_mask(name,point,mode),options.reach)
    if not faces.any() or not vertices[point]:
        raise ValueError("The offset excludes the picked feature.")
    return Patch(mode,point,vertices,faces)


def check_edit_source(name):
    if source_hash(name)!=study(name)[0]["surface_sha256"]:
        raise ValueError("Feature editor and routed source surfaces differ.")


def describe(criteria):
    name,point,_,_ = criteria
    patch = selection(*criteria)
    _,surface,_,fields,_ = study(name)
    faces = np.flatnonzero(patch.faces)
    return dict(faces=encoded(faces,"<u4"),count=len(faces),method=patch.method,vertex=point,
                share=surface.area_faces[faces].sum()/surface.area,patches=np.unique(fields["segments"][faces]).tolist(),
                regions=np.unique(fields["region"][faces]).tolist(),dimensions=np.unique(fields["dimension"][faces]).tolist())


def patch_cut(name,patch):
    case = specimen(name)
    if not single_boundary(case.surface,patch.faces):
        raise ValueError("The selected region needs one closed attachment for removal.")
    members,heights = attachment(case,patch.vertices,patch.faces)
    try:
        return checked_cut(name,members,heights)
    except ValueError:
        rim = case.surface.vertices[rim_vertices(case.surface,patch.faces)]
        return checked_cut(name,members,cKDTree(rim).query(case.model[0])[0])


@lru_cache(maxsize=6)
def changed(name,point,mode,options):
    check_edit_source(name)
    patch = selection(name,point,mode,options)
    if patch.method=="relief":
        surface,stats = relief_edit(name,point,options)
        return outward(surface),None,stats
    if mode in MASKS:
        native,mask,stats = patch_cut(name,patch)
    elif options.reach:
        native,mask,stats = extended_cut(name,point,options)
    else:
        native,mask,stats = edit(name,patch.index)
    lattice,_ = reference(name)
    return outward(surface_from_mask(mask,*lattice[:2])),native,stats


def patch_obj(criteria):
    _,surface,_,_,_ = study(criteria[0])
    patch = selection(*criteria)
    part = mesh(surface.vertices,surface.faces[patch.faces])
    part.remove_unreferenced_vertices()
    return part.export(file_type="obj").encode()
