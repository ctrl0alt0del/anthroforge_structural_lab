"""Replace a small interior curve group by a disk only if its collar and carrier support agree."""
from collections import Counter
import numpy as np
from common import incidence, interpolate, intersection_report, mesh
from rim_prune import groups
from rim_disks import boundary
from rim_lobes import prune_lobes


def small_groups(v, f):
    e, _, degree = incidence(f)
    net = e[degree != 2]
    labels = groups(len(v), net)
    sets = {}
    for label, count in sorted(Counter(labels[net[:, 0]]).items()):
        if count <= 6:
            edges = net[labels[net[:, 0]] == label]
            sets[label] = np.unique(edges)
    return sets


def collar(faces, local, degree, idx, edges):
    inside = np.bincount(idx[local].ravel(), minlength=len(edges))
    interface = (inside > 0) & (degree > inside)
    if np.any(degree[interface] != 2) or not interface.any():
        return None
    ring = boundary(edges[interface])
    source_vertices = np.unique(faces[local])
    contacts = np.intersect1d(source_vertices, faces[~local])
    chi = len(source_vertices) - int((inside > 0).sum()) + int(local.sum())
    if chi != 1 or not np.array_equal(np.sort(ring), contacts):
        return None
    return ring


def samples(v, r, tri):
    points = v[tri]
    rr = r[tri]
    p = np.concatenate((points, (points + np.roll(points, 1, axis=1)) / 2, points.mean(axis=1)[:, None]), axis=1)
    s = np.column_stack((rr, (rr + np.roll(rr, 1, axis=1)) / 2, rr.mean(axis=1)))
    return p.reshape(-1, 3), s.ravel()


def local_error(v, r, one, two):
    p, s = samples(v, r, one)
    d, field = interpolate(p, v, two, r)
    return max(d.max(), abs(field - s).max())


def replace(v, r, faces, vertices, scale):
    reduced, count = prune_lobes(v, r, faces, vertices, scale, local_error)
    if count:
        return reduced, "removed attached page"
    return replace_collar(v, r, faces, vertices, scale)


def replace_collar(v, r, faces, vertices, scale):
    e, idx, degree = incidence(faces)
    if not np.any((degree > 2) & np.isin(e, vertices).all(axis=1)):
        return faces, "open rim only"
    local = np.isin(faces, vertices).any(axis=1)
    side = np.bincount(idx[local].ravel(), minlength=len(e))
    if np.any((degree != 2) & (side == degree) & ~np.isin(e, vertices).all(axis=1)):
        return faces, "other curves in neighborhood"
    try:
        ring = collar(faces, local, degree, idx, e)
    except ValueError:
        ring = None
    if ring is None:
        return faces, "non-disk attachment"
    return fit_fan(v, r, faces, local, ring, vertices, scale)


def fit_fan(v, r, faces, local, ring, vertices, scale):
    best = "outside tolerance"
    by_center = np.argsort(np.linalg.norm(v[vertices] - v[ring].mean(axis=0), axis=1), kind="stable")
    for center in vertices[by_center]:
        fan = np.column_stack((np.full(len(ring), center), ring, np.roll(ring, -1)))
        area = np.linalg.norm(np.cross(v[fan[:, 1]] - v[center], v[fan[:, 2]] - v[center]), axis=1)
        if area.min() <= 1e-14 or max(local_error(v, r, faces[local], fan), local_error(v, r, fan, faces[local])) > scale:
            continue
        proposed = np.vstack((faces[~local], fan))
        if not intersection_report(mesh(v, proposed))["pair_count"]:
            return proposed, "replaced"
        best = "triangle crossing"
    return faces, best


def repair(model, scale):
    v, faces, _, _, r = model
    shapes = small_groups(v, faces)
    notes = []
    for vertices in shapes.values():
        extent = float(np.linalg.norm(np.ptp(v[vertices], axis=0)))
        if extent > 3 * scale:
            notes.append(dict(vertices=vertices.tolist(), span=extent, status="long in 3D"))
            continue
        faces, status = replace(v, r, faces, vertices, scale)
        notes.append(dict(vertices=vertices.tolist(), span=extent, status=status))
    return faces, notes
