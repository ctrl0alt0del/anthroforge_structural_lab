"""Verify elementary collapses onto the attachment before deleting a selected sheet patch."""
import numpy as np
from common import incidence
from detail_islands import diameter, nearby_carrier
from measure import directed_surface
from patches import manifold_patches
from sheet_pages import closure, collapse_certificate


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
