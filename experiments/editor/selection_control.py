"""Adjust a seeded region by distance along the surface; keep the chosen interpretation explicit."""
from dataclasses import dataclass
from functools import lru_cache
from typing import NamedTuple

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, dijkstra

from model import specimen
from relief import relief
from surface_parts import parts, surface_network


class Settings(NamedTuple):
    mode: str = "auto"
    scale: int = 25
    reach: float = 0


@dataclass
class Patch:
    method: str
    index: int
    vertices: np.ndarray
    faces: np.ndarray


def settings(raw):
    if not isinstance(raw,dict) or set(raw)-{"mode","scale","reach"}:
        raise ValueError("Invalid selection settings.")
    mode,scale,reach = Settings(**raw)
    if mode not in ("auto","part","relief") or type(scale)!=int or not 2<=scale<=40:
        raise ValueError("Choose a supported feature mode and fit radius.")
    if type(reach) not in (float,int) or not -6<=reach<=16 or not float(2*reach).is_integer():
        raise ValueError("Choose a boundary offset from -6% to +16% in half-percent steps.")
    return Settings(mode,scale,reach)


def rim_vertices(surface, faces):
    adj = surface.face_adjacency
    return np.unique(surface.face_adjacency_edges[faces[adj[:,0]]!=faces[adj[:,1]]])


@lru_cache(maxsize=36)
def offset_field(key, method, index, scale):
    surface = specimen(key).surface
    if method=="part":
        _,vertices,faces = parts(key)[index]
    else:
        data = relief(key,index,scale)
        vertices,faces = data.vertices,data.faces
    rim = rim_vertices(surface,faces)
    if not len(rim):
        raise ValueError("This selection has no attachment boundary.")
    dist = dijkstra(surface_network(surface),indices=rim,min_only=True,directed=False)
    return np.where(vertices,-dist,dist)/np.linalg.norm(surface.extents)*100


def adjusted(key, base, options):
    if options.reach==0:
        return base
    field = offset_field(key,base.method,base.index,options.scale if base.method=="relief" else 0)
    triangles = specimen(key).surface.faces
    return Patch(base.method,base.index,field<=options.reach,field[triangles].mean(1)<=options.reach)


def choose_part(key, vertex, options):
    rows = parts(key)
    for i,(_,vertices,faces) in enumerate(rows):
        if vertices[vertex]:
            return adjusted(key,Patch("part",i,vertices,faces),options)
    if options.reach>0 and rows:
        distance,i = min((offset_field(key,"part",i,0)[vertex],i) for i in range(len(rows)))
        if distance<=options.reach:
            _,vertices,faces = rows[i]
            return adjusted(key,Patch("part",i,vertices,faces),options)
    return None


def clicked_component(surface, patch, vertex):
    ids = np.flatnonzero(patch.faces)
    adj = surface.face_adjacency
    a,b = np.searchsorted(ids,adj[patch.faces[adj].all(1)]).T
    graph = csr_matrix((np.ones(len(a)),(a,b)),shape=(len(ids),)*2)
    _,labels = connected_components(graph,directed=False)
    incident = surface.vertex_faces[vertex]
    hits = incident[(incident>=0)&patch.faces[incident]]
    if not len(hits):
        raise ValueError("The boundary excludes the clicked face. Increase the reach.")
    faces = np.zeros_like(patch.faces)
    faces[ids[labels==labels[np.searchsorted(ids,hits[0])]]] = True
    vertices = np.zeros_like(patch.vertices)
    vertices[surface.faces[faces].ravel()] = True
    return Patch(patch.method,patch.index,vertices & patch.vertices,faces)


@lru_cache(maxsize=32)
def resolve(key, vertex, options):
    surface = specimen(key).surface
    if type(vertex)!=int or not 0<=vertex<len(surface.vertices):
        raise ValueError("Click a point on the source surface.")
    patch = choose_part(key,vertex,options) if options.mode!="relief" else None
    if patch is None:
        if options.mode=="part":
            raise ValueError("No protrusion here at this boundary. Increase the reach or choose Raised detail.")
        result = relief(key,vertex,options.scale)
        patch = adjusted(key,Patch("relief",vertex,result.vertices,result.faces),options)
    if not patch.vertices[vertex] or not patch.faces.any():
        raise ValueError("This boundary excludes your click. Increase the reach or click closer to the tip.")
    return clicked_component(surface,patch,vertex) if options.reach or patch.method=="relief" else patch
