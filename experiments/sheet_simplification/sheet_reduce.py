"""Retriangulate by legal edge contractions, retaining original face and vertex identities."""
import numpy as np
from common import incidence
from contractions import Vivodtzev, strata_ok
from rim_graph import pure_after
from rim_safe import guarded_passes
from sheet_strokes import record


def compact(model, triangles, face_ids):
    xyz, _, free, isolated, radius = model
    free = np.asarray(free, int).reshape(-1, 2)
    isolated = np.asarray(isolated, int)
    used = np.unique(np.concatenate((triangles.ravel(), free.ravel(), isolated)))
    index = np.full(len(xyz), -1, int)
    index[used] = np.arange(len(used))
    result = xyz[used], index[triangles], index[free], index[isolated], radius[used]
    return result, used, np.asarray(face_ids, int)


def boundary_quadrics(state, faces):
    edges, _, degree = incidence(faces)
    a, b = edges[degree != 2].T
    tangent = state.points[b] - state.points[a]
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    planes = np.eye(3) - tangent[:, :, None] * tangent[:, None, :]
    offset = -np.einsum("ijk,ik->ij", planes, state.points[a])
    rows = np.concatenate((planes, offset[:, :, None]), axis=2)
    q = rows.transpose(0, 2, 1) @ rows
    for vertices in (a, b):
        np.add.at(state.q, vertices, q)


class SheetContractions(Vivodtzev):
    labels = None

    def cost(self, u, v):
        cost = np.maximum(super().cost(u, v), abs(self.radii[u] - self.radii[v]))
        if self.labels is None:
            return cost
        crossing = np.any(self.labels[u] != self.labels[v], axis=-1)
        distance = np.linalg.norm(self.points[u] - self.points[v], axis=-1)
        return np.maximum(cost, np.where(crossing, distance, 0.))

    def permitted(self, u, v):
        return u not in self.locked and pure_after(self, u, v) and strata_ok(self, u, v)


def triangulate(model, face_ids, scale, protected=(), labels=None):
    local, source, ids = compact(model, model[1][face_ids], face_ids)
    locked = set(np.flatnonzero(np.isin(source, list(protected)))) | set(local[2].ravel()) | set(local[3])
    state = SheetContractions(local, scale, locked)
    state.labels = labels[source] if labels is not None else None
    boundary_quadrics(state, local[1])
    guarded_passes(state)
    parent = np.arange(len(source))
    for u, v in reversed(state.moves):
        parent[u] = parent[v]
    mapped = source[parent[local[1]]]
    keep = np.all(mapped != np.roll(mapped, 1, axis=1), axis=1)
    moves = [(int(source[u]), int(source[v])) for u, v in state.moves]
    return *compact(model, mapped[keep], ids[keep]), moves


def reindex(curve, index, degree):
    parts = []
    for path, weights in zip(curve["vertices"], curve["weights"]):
        ids = index[path]
        keep = ids >= 0
        if not keep[0] or not keep[-1]:
            raise ValueError("A curve handle was contracted")
        parts.append((ids[keep], np.asarray(weights)[keep]))
    return record(parts, degree)


def retessellate(model, curves, scale, labels=None):
    handles = {v for curve in curves for v in curve["controls"]}
    result, vertices, faces, moves = triangulate(model, np.arange(len(model[1])), scale, handles, labels)
    index = np.full(len(model[0]), -1, int)
    index[vertices] = np.arange(len(vertices))
    edges, _, n = incidence(result[1])
    degree = dict(zip(map(tuple, edges[n != 2]), map(int, n[n != 2])))
    bindings = [reindex(curve, index, degree) for curve in curves]
    return result, vertices, faces, moves, bindings
