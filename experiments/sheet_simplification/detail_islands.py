"""Remove short supported terminal sheets using physical diameter and actual attachment."""
import numpy as np
from scipy.spatial.distance import pdist
from common import incidence
from measure import directed_surface
from patches import manifold_patches
from rim_graph import point_contacts
from rim_lobes import attached_disk
from rim_prune import groups


def diameter(points):
    return float(pdist(points).max()) if len(points) > 1 else 0.


def wire_groups(vertices, faces):
    edges, _, counts = incidence(faces)
    marked = edges[counts != 2]
    labels = groups(len(vertices), marked)[marked[:, 0]]
    result = []
    for label in np.unique(labels):
        nodes = np.unique(marked[labels == label])
        result.append(dict(ids=nodes.tolist(), edges=int((labels == label).sum()), span=diameter(vertices[nodes])))
    return result


def nearby_carrier(patch, other):
    contact = np.intersect1d(patch, other)
    first = other[np.isin(other, contact).any(axis=1)]
    return other[np.isin(other, np.unique(first)).any(axis=1)]


def removable(vertices, patch, other, radii, support):
    if not len(other) or not attached_disk(patch, other) or point_contacts(patch):
        return False
    degrees = incidence(patch)[2]
    if degrees.max() > 2 or not np.any(degrees == 1):
        return False
    source = vertices, patch, [], [], radii
    carrier = vertices, nearby_carrier(patch, other), [], [], radii
    position, radius, _ = directed_surface(source, carrier, support / 3)
    return max(position, radius) <= support


def small_pages(vertices, faces, active, span, islands_only=False):
    proposals = []
    islands = {v for g in wire_groups(vertices, faces[active]) if g["span"] <= span for v in g["ids"]}
    for local in manifold_patches(faces[active]):
        ids = active[local]
        if islands_only and islands.isdisjoint(faces[ids].ravel()):
            continue
        points = vertices[np.unique(faces[ids])]
        if np.ptp(points, axis=0).max() > span:
            continue
        size = diameter(points)
        if size <= span:
            proposals.append((size, int(ids.min()), ids))
    return sorted(proposals, key=lambda p: (islands.isdisjoint(faces[p[2]].ravel()), *p[:2]))


def remove_pages(model, limit, support, allowed=None, islands_only=False):
    vertices, faces, _, _, radii = model
    active = np.ones(len(faces), bool)
    history = []
    while limit > 0:
        count = len(history)
        for size, _, ids in small_pages(vertices, faces, np.flatnonzero(active), limit, islands_only):
            retained = active.copy()
            retained[ids] = False
            if removable(vertices, faces[ids], faces[retained], radii, support) and (allowed is None or allowed(vertices, faces[retained])):
                active = retained
                history.append(dict(diameter=size, faces=ids.tolist()))
        if len(history) == count:
            break
    return np.flatnonzero(active), history


def cleanup(model, limit, support, budgets):
    ids, history = remove_pages(model, limit, support, budgets[0])
    if budgets[1] is None or not limit:
        return ids, history
    vertices, faces, _, _, radii = model
    trimmed = vertices, faces[ids], [], [], radii
    final, extra = remove_pages(trimmed, limit, support, budgets[1], islands_only=True)
    for page in extra:
        history.append(dict(diameter=page["diameter"], faces=ids[page["faces"]].tolist(), isolated_pass=True))
    return ids[final], history
