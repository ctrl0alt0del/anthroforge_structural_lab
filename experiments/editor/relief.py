"""Find a connected raised detail above a robust quadratic fit to the surrounding surface."""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.sparse.csgraph import dijkstra

from features import connected_region
from guidance import mesh
from intersections import intersection_report
from model import specimen
from phase1_extract import area_mass
from surface_parts import surface_network


@dataclass
class Relief:
    heights: np.ndarray
    normal: np.ndarray
    domain: np.ndarray
    vertices: np.ndarray
    faces: np.ndarray


def robust_quadratic(design, heights, weights, radius):
    weight = weights/weights.mean()
    original = weight.copy()
    for _ in range(10):
        root = np.sqrt(weight)
        fit,_,rank,_ = np.linalg.lstsq(design*root[:,None],heights*root,rcond=None)
        if rank!=6:
            raise ValueError("Too little surrounding surface for this fit. Increase the fit radius.")
        residual = heights-design@fit
        deviation = max(np.median(abs(residual-np.median(residual)))*1.4826,radius*.0005)
        weight = original/(1+(residual/(2.38*deviation))**2)**2
    return fit


def reference_chart(surface, seed, band, weights, radius):
    normal = (surface.vertex_normals[band]*weights[band,None]).sum(0)
    if np.linalg.norm(normal)<.5*weights[band].sum():
        raise ValueError("This neighborhood wraps around the surface. Reduce the fit radius.")
    normal /= np.linalg.norm(normal)
    basis = np.linalg.svd(normal[None,:],full_matrices=True)[2][1:]
    centered = surface.vertices-surface.vertices[seed]
    x,y = (centered@basis.T/radius).T
    design = np.column_stack((np.ones(len(x)),x,y,x*x,x*y,y*y))
    facing = surface.vertex_normals@normal
    fit_band = band & (facing>.25)
    if fit_band.sum()<12:
        raise ValueError("Too few surface samples. Increase the fit radius.")
    fit = robust_quadratic(design[fit_band],centered[fit_band]@normal,weights[fit_band],radius)
    return centered@normal-design@fit,normal,facing,fit_band


def raised_patch(surface, seed, scale):
    graph = surface_network(surface)
    distance = dijkstra(graph,indices=seed,directed=False)
    radius = np.linalg.norm(surface.extents)*scale/100
    weights = area_mass(surface.vertices,surface.faces)[1]
    h,normal,facing,band = reference_chart(surface,seed,distance<radius,weights,radius)
    noise = np.median(abs(h[band]-np.median(h[band])))
    if h[seed]<=max(1.5*noise,.002*radius):
        raise ValueError("The click has no distinct rise at this scale. Try the crest or change the fit radius.")
    domain = (facing>-.08) & (distance<3*radius)
    allowed = (h>max(.12*h[seed],.002*radius)) & domain
    vertices,faces = connected_cap(surface,graph,allowed,seed)
    return Relief(h,normal,domain,vertices,faces)


def connected_cap(surface, graph, allowed, seed):
    vertices = np.zeros(len(allowed),bool)
    vertices[connected_region(graph,allowed,seed)] = True
    faces = vertices[surface.faces].sum(1)>=2
    if faces.sum()<3:
        raise ValueError("The fit found too little raised surface. Increase the fit radius.")
    return vertices,faces


@lru_cache(maxsize=12)
def seed_relief(key, vertex, scale):
    return raised_patch(specimen(key).surface,vertex,scale)


def refine_crest(key, crest, scale):
    try:
        return seed_relief(key,crest,scale)
    except ValueError:
        return None


@lru_cache(maxsize=12)
def relief(key, vertex, scale):
    result = seed_relief(key,vertex,scale)
    surface = specimen(key).surface
    visited = {vertex}
    for _ in range(3):
        crest = int(np.argmax(np.where(result.vertices,result.heights,-np.inf)))
        if crest in visited:
            break
        visited.add(crest)
        candidate = refine_crest(key,crest,scale)
        if candidate is None or not candidate.vertices[vertex] or surface.area_faces[candidate.faces].sum()>surface.area_faces[result.faces].sum()*1.01:
            break
        result = candidate
    return result


def capped_surface(surface, result, vertices):
    points = surface.vertices.copy()
    lowered = vertices & (result.heights>0)
    if (lowered & ~result.domain).any():
        raise ValueError("Surface selected. This boundary extends beyond the fitted neighborhood. Reduce the offset or increase the fit radius.")
    points[lowered] -= result.heights[lowered,None]*result.normal
    target = mesh(points,surface.faces)
    alignment = np.einsum("ij,ij->i",target.face_normals,surface.face_normals)
    if not lowered.any() or np.any(alignment<=0) or not target.is_watertight or not target.is_winding_consistent:
        raise ValueError("Surface selected. This cap would fold or open the mesh. Adjust the fit radius or boundary.")
    if not 0<target.volume<surface.volume or intersection_report(target)["pair_count"]:
        raise ValueError("Surface selected. This cap failed the volume or crossing check. Try a narrower boundary.")
    return target,int(lowered.sum())
