"""Remove a supported face at an exposed junction, leaving the incident carrier faces in place."""
import numpy as np
from common import incidence, interpolate
from rim_prune import incident, peel_face


def supported(model, faces, i, neighbors, tol):
    if not len(neighbors):
        return False
    v, _, _, _, r = model
    pts = v[faces[i]]
    values = r[faces[i]]
    samples = np.vstack((pts, pts.mean(axis=0), (pts + np.roll(pts, 1, axis=0)) / 2))
    field = np.r_[values, values.mean(), (values + np.roll(values, 1)) / 2]
    dist, other = interpolate(samples, v, faces[neighbors], r)
    return np.maximum(dist, abs(field - other)).max() <= tol


def retire(i, faces, idx, stars, degree, uses, active, model, tol):
    counts = degree[idx[i]]
    if not np.any(counts == 1) or np.any(counts == 2) or not peel_face(faces[i], idx[i], degree, uses):
        return
    neighbors = np.unique(np.concatenate([stars[e] for e in idx[i]]))
    neighbors = neighbors[(neighbors != i) & active[neighbors]]
    if supported(model, faces, i, neighbors, tol):
        active[i] = False
        degree[idx[i]] -= 1
        uses[faces[i]] -= 1


def prune_fins(model, ids, tol):
    v, source = model[:2]
    faces = source[ids]
    _, stars, degree = incident(faces)
    idx = incidence(faces)[1]
    uses = np.bincount(faces.ravel(), minlength=len(v))
    active = np.ones(len(faces), bool)
    tri = v[faces]
    order = np.argsort(np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1), kind="stable")
    while True:
        count = active.sum()
        for i in order[active[order]]:
            retire(i, faces, idx, stars, degree, uses, active, model, tol)
        if count == active.sum():
            return ids[active]
