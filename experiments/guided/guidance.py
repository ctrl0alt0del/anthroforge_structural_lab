"""Turn source-surface marks into a local fairing target or a protected ridge."""
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import diags
from scipy.sparse.csgraph import dijkstra
from scipy.sparse.linalg import spsolve
from scipy.spatial.distance import cdist

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from phase0 import graph, mesh
from phase1_extract import area_mass, signed_distance, stiffness
from intersections import intersection_report


def brush_radius(surface):
    return max(.035*np.linalg.norm(surface.extents),5.5*np.median(surface.edges_unique_length))


def normal_fairing(surface, ids):
    points,faces = surface.vertices,surface.faces
    normals = surface.vertex_normals[ids]
    mass = area_mass(points,faces)[1]
    op = diags(1/np.sqrt(mass)) @ stiffness(points,faces)
    local = op[:,ids].tocsc()
    gradient = op @ points
    systems = [local @ diags(n) for n in normals.T]
    lhs = sum(a.T @ a for a in systems).tocsc()
    rhs = -sum(a.T @ g for a,g in zip(systems,gradient.T))
    return spsolve(lhs,rhs)


def fair_target(surface, vertex):
    radius = brush_radius(surface)
    distance = dijkstra(graph(surface),directed=False,indices=int(vertex),limit=radius)
    ids = np.flatnonzero(distance<radius)
    displacement = np.clip(normal_fairing(surface,ids),-.3*radius,0)
    points = surface.vertices.copy()
    for factor in (1.,.5,.25,0.):
        points[ids] = surface.vertices[ids]+factor*displacement[:,None]*surface.vertex_normals[ids]
        target = mesh(points.copy(),surface.faces)
        if np.min(np.sum(target.face_normals*surface.face_normals,axis=1))>0 and not intersection_report(target)["pair_count"]:
            return target,dict(radius=float(radius),patch_vertices=len(ids),max_inward=float(-displacement.min()*factor),step=factor)
    raise ValueError("Input surface has no valid local fairing step")


def shrink_radii(surface, target, model):
    before,after = [signed_distance(s)(model[0]) for s in (surface,target)]
    radii = np.maximum(0,model[-1]-np.maximum(0,after-before))
    return (*model[:-1],radii)


def connected_stroke(network, stroke):
    ids = {stroke[0]}
    for a,b in zip(stroke,stroke[1:]):
        if a==b:
            continue
        _,previous = dijkstra(network,directed=False,indices=a,return_predecessors=True)
        while b!=a:
            if b<0:
                raise ValueError("Stroke crosses disconnected source surfaces")
            ids.add(b)
            b = previous[b]
    return sorted(ids)


def stroke_owners(surface, model, stroke):
    network = graph(surface)
    ids = connected_stroke(network,stroke)
    radius = .018*np.linalg.norm(surface.extents)
    distances = dijkstra(network,directed=False,indices=ids,min_only=True,limit=radius)
    ribbon = surface.vertices[distances<=radius]
    residual = abs(cdist(ribbon,model[0])-model[-1])
    return set(np.argmin(residual,axis=1).tolist())


def simulated_stroke(surface):
    x,y,z = surface.vertices.T
    knots = np.linspace(np.quantile(x,.15),np.quantile(x,.85),31)
    half_band = np.ptp(x)/32
    result = []
    for k in knots:
        nearby = np.flatnonzero(abs(x-k)<half_band)
        result.append(int(nearby[np.argmax(z[nearby])]))
    return list(dict.fromkeys(result))


def guided_input(surface, model, mark):
    if mark["action"]=="smooth":
        target,metrics = fair_target(surface,mark["vertices"][0])
        amended = shrink_radii(surface,target,model)
        metrics["changed_radii"] = int(np.sum(amended[-1]<model[-1]-1e-10))
        return amended,set(),target,metrics
    if mark["action"]=="keep":
        owners = stroke_owners(surface,model,mark["vertices"])
        return model,owners,None,dict(ribbon_owners=len(owners))
    raise ValueError("Unknown mark action")
