"""Distinguish a short attached page from a genuine hole using its actual triangle attachment."""
import numpy as np
from common import incidence
from patches import manifold_patches
from rim_prune import groups


def attached_disk(faces, other):
    edges, _, _ = incidence(faces)
    vertices = np.unique(faces)
    if len(vertices) - len(edges) + len(faces) != 1:
        return False
    contact = np.intersect1d(vertices, other)
    outer = set(map(tuple, incidence(other)[0]))
    shared = np.array([e for e in edges if tuple(e) in outer], int).reshape(-1, 2)
    if len(contact) != len(shared) + 1:
        return False
    label = groups(int(vertices.max() + 1), shared)
    return len(set(label[contact])) == 1


def candidates(v, faces, vertices, tol):
    edge, idx, degree = incidence(faces)
    target = np.isin(edge, vertices).all(axis=1) & (degree != 2)
    for ids in manifold_patches(faces):
        used = np.unique(idx[ids])
        marks = used[degree[used] != 2]
        if not len(marks) or not target[marks].all():
            continue
        if np.linalg.norm(np.ptp(v[faces[ids]].reshape(-1, 3), axis=0)) <= 4 * tol:
            yield ids


def prune_lobes(v, r, faces, vertices, tol, distance):
    for ids in sorted(candidates(v, faces, vertices, tol), key=len):
        keep = np.ones(len(faces), bool)
        keep[ids] = False
        if not keep.any() or not attached_disk(faces[ids], faces[keep]):
            continue
        if distance(v, r, faces[ids], faces[keep]) <= tol:
            return faces[keep], len(ids)
    return faces, 0
