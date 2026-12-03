"""Verify elementary collapses onto the attachment before deleting a selected sheet patch."""
from itertools import combinations
import numpy as np
from common import incidence
from detail_islands import diameter, nearby_carrier
from measure import directed_surface
from patches import manifold_patches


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


def attached_page(faces, edge):
    hits = np.flatnonzero(np.isin(faces,edge).sum(axis=1)==2)
    pages = [p for p in manifold_patches(faces) if np.intersect1d(hits,p).size]
    if len(pages)<2:
        raise ValueError("The marked seam has no separate attached patch")
    return min(pages,key=lambda p:(len(p),int(p.min())))


def certify_flap(model, edge, diagonal):
    xyz,faces,_,_,r = model
    patch = attached_page(faces,edge)
    other = np.delete(faces,patch,axis=0)
    proof = collapse_certificate(faces[patch],other)
    span = diameter(xyz[np.unique(faces[patch])])/diagonal
    local = nearby_carrier(faces[patch],other)
    pos,rad,n = directed_surface((xyz,faces[patch],[],[],r),(xyz,local,[],[],r),.001*diagonal)
    accepted = proof is not None and span <= .08 and max(pos,rad) <= .03*diagonal
    return dict(faces=patch.tolist(),maximum_incidence=int(incidence(faces[patch])[2].max()),
                diameter=span,support_position=pos/diagonal,support_radius=rad/diagonal,samples=n,
                collapses=proof,accepted=bool(accepted))
