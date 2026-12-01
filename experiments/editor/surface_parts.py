"""Find compact, connected protrusions bounded by a short surface contour."""
from functools import lru_cache

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, dijkstra

from model import specimen


def surface_network(surface):
    a,b = surface.edges_unique.T
    weights = surface.edges_unique_length
    return csr_matrix((np.tile(weights,2),(np.r_[a,b],np.r_[b,a])),shape=(len(surface.vertices),)*2)


def anchor_fields(surface, count=20):
    graph = surface_network(surface)
    nearest = np.full(len(surface.vertices),np.inf)
    seed = np.linalg.norm(surface.vertices-surface.center_mass,axis=1).argmin()
    for _ in range(min(count,len(nearest))):
        field = dijkstra(graph,indices=int(seed),directed=False)
        if not np.isfinite(field).all():
            raise ValueError("Select a connected input surface.")
        yield field
        nearest = np.minimum(nearest,field)
        seed = nearest.argmax()


def contour_length(heights, triangles, active, level):
    h,p = heights[active],triangles[active]
    step = np.roll(h,-1,axis=1)-h
    ratios = np.divide(level-h,step,out=np.zeros_like(step),where=step!=0)
    inside = h>level
    crosses = inside!=np.roll(inside,-1,axis=1)
    points = (p+ratios[:,:,None]*(np.roll(p,-1,axis=1)-p))[crosses].reshape(-1,2,3)
    return np.linalg.norm(points[:,0]-points[:,1],axis=1).sum()


def partial_area(heights, faces, level):
    low,mid,high = np.sort(heights,axis=1).T
    below = level<mid
    area = np.empty(len(low))
    area[below] = (level-low[below])**2/((high[below]-low[below])*(mid[below]-low[below]))
    area[~below] = 1-(high[~below]-level)**2/((high[~below]-low[~below])*(high[~below]-mid[~below]))
    return area@faces


def sweep(surface, field, levels):
    heights = field[surface.faces]
    low,high = heights.min(1),heights.max(1)
    order = np.argsort(high)
    complete = np.r_[0.,surface.area_faces[order].cumsum()]
    areas = complete[np.searchsorted(high[order],levels,side="right")]
    perimeter = []
    for i,t in enumerate(levels):
        active = (low<t)&(high>t)
        areas[i] += partial_area(heights[active],surface.area_faces[active],t)
        perimeter.append(contour_length(heights,surface.triangles,active,t))
    return areas/surface.area,gaussian_filter1d(perimeter,2)


def neck_levels(surface, field):
    levels = np.linspace(0,field.max(),160)
    fractions,perimeter = sweep(surface,field,levels)
    denominator = np.sqrt(np.maximum(fractions*(1-fractions),1e-9)*surface.area)
    scores = perimeter/denominator
    minima = find_peaks(-scores,prominence=.06)[0]
    return [(scores[i],levels[i]) for i in minima if .008<fractions[i]<.35 and scores[i]<2.6]


def single_boundary(surface, selected):
    adj = surface.face_adjacency
    crossing = selected[adj[:,0]]!=selected[adj[:,1]]
    edges = surface.face_adjacency_edges[crossing]
    if not len(edges):
        return False
    vertices,ends = np.unique(edges,return_inverse=True)
    a,b = ends.reshape(-1,2).T
    if not np.all(np.bincount(np.r_[a,b])==2):
        return False
    graph = csr_matrix((np.ones(len(a)),(a,b)),shape=(len(vertices),)*2)
    return connected_components(graph,directed=False,return_labels=False)==1


def proposals(surface):
    found = []
    for field in anchor_fields(surface):
        for score,level in neck_levels(surface,field):
            faces = field[surface.faces].mean(1)<=level
            if single_boundary(surface,faces):
                found.append((float(score),field<=level,faces))
    return sorted(found,key=lambda item:item[0])


@lru_cache(maxsize=4)
def parts(key):
    return proposals(specimen(key).surface)


def pick(key, vertex):
    size = len(specimen(key).surface.vertices)
    if type(vertex)!=int or not 0<=vertex<size:
        raise ValueError("Choose a point on the source surface.")
    for i,(_,vertices,_) in enumerate(parts(key)):
        if vertices[vertex]:
            return i
    raise ValueError("No distinct protrusion with a closed attachment was found at this point.")
