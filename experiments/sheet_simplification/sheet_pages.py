"""Remove supported patches only when they retract onto their retained attachments."""
from heapq import heapify, heappop, heappush
import numpy as np
from measure import directed_surface
from patches import manifold_patches
from itertools import combinations


def vertex_faces(faces, count):
    stars = [set() for _ in range(count)]
    for i,face in enumerate(faces):
        for v in face:
            stars[v].add(i)
    return stars


def local_carrier(faces, stars, patch, active):
    corners = np.unique(faces[patch])
    near = set().union(*(stars[v] for v in corners)) - set(patch)
    ids = sorted(i for i in near if active[i])
    if not ids:
        return np.empty((0,3),int)
    neighbors = set().union(*(stars[v] for v in np.unique(faces[ids]))) - set(patch)
    return faces[sorted(i for i in neighbors if active[i])]


def supported_page(model, patch, local, limits, protected):
    budget, spacing = limits
    xyz,faces,_,_,r = model
    if not len(local) or np.intersect1d(faces[patch],protected).size:
        return None
    group = faces[patch]
    if not np.intersect1d(group,local).size:
        return None
    pos,rad,_ = directed_surface((xyz,group,[],[],r),(xyz,local,[],[],r),spacing)
    if max(pos,rad)>budget:
        return None
    proof = collapse_certificate(group,local)
    if proof is None:
        return None
    return dict(faces=patch.tolist(),retraction=proof,position=pos,radius=rad)


def evaluate(model, active, stars, patch, limits, protected):
    carrier = local_carrier(model[1], stars, patch, active)
    return supported_page(model, patch, carrier, limits, protected)


def sweep(model, active, stars, limits, protected):
    live = np.flatnonzero(active)
    patches = [live[p] for p in manifold_patches(model[1][live])]
    queue = [(0., len(p), i) for i, p in enumerate(patches)]
    heapify(queue)
    accepted = []
    while queue:
        cost, size, i = heappop(queue)
        proof = evaluate(model, active, stars, patches[i], limits, protected)
        if proof and max(proof["position"], proof["radius"]) > cost:
            heappush(queue, (max(proof["position"], proof["radius"]), size, i))
        elif proof:
            active[patches[i]] = False
            accepted.append(proof)
    return accepted


def prune(model, budget, spacing):
    points,faces,free,_,_ = model
    active = np.ones(len(faces),bool)
    stars = vertex_faces(faces,len(points))
    history = []
    limits = budget, max(spacing, budget / 3)
    while batch := sweep(model,active,stars,limits,np.asarray(free,int).ravel()):
        history.extend(batch)
    return np.flatnonzero(active),history


def closure(faces):
    return {part for face in faces for k in (1,2,3) for part in combinations(sorted(map(int,face)),k)}


def free_pair(active, protected):
    for face in sorted(active-protected,key=lambda s:(-len(s),s)):
        cofaces = [s for s in active if len(s)==len(face)+1 and set(face).issubset(s)]
        if len(cofaces)==1 and cofaces[0] not in protected:
            return face,cofaces[0]
    return None


def collapse_certificate(patch, carrier):
    active = closure(patch)
    protected = active & closure(carrier)
    history = []
    while active != protected:
        pair = free_pair(active,protected)
        if pair is None:
            return None
        history.append(pair)
        active.difference_update(pair)
    return history
