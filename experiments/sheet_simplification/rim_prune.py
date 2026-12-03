"""Trace raw singular curves, pair smoothly continuing faces, and identify supported side sheets."""
from collections import Counter, defaultdict
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from common import incidence, interpolate


def groups(n, pairs):
    edges = np.asarray(pairs, int).reshape(-1, 2)
    graph = coo_matrix((np.ones(len(edges)), edges.T), shape=(n, n))
    return connected_components(graph, directed=False)[1]


def incident(f):
    edges, idx, n = incidence(f)
    ids = np.argsort(idx.ravel(), kind="stable") // 3
    return edges, np.split(ids, np.cumsum(n)[:-1]), n


def continuation(edge, ids, xyz, faces):
    if len(ids) == 2:
        return [tuple(ids)]
    a, b = xyz[edge]
    axis = (b - a) / np.linalg.norm(b - a)
    radial = xyz[faces[ids]].mean(axis=1) - a
    radial -= np.outer(radial @ axis, axis)
    radial /= np.linalg.norm(radial, axis=1)[:, None]
    rows, cols = np.triu_indices(len(ids), 1)
    angles = (radial[rows] * radial[cols]).sum(axis=1)
    return pair_opposites(ids, rows, cols, angles)


def pair_opposites(ids, rows, cols, cosine):
    used, pairs = set(), []
    for k in np.argsort(cosine, kind="stable"):
        a, b = ids[rows[k]], ids[cols[k]]
        if cosine[k] < -.5 and a not in used and b not in used:
            pairs.append((a, b))
            used.update((a, b))
    return pairs


def page_labels(v, f):
    edges, stars, _ = incident(f)
    pairs = [pair for e, ids in zip(edges, stars) if len(ids) > 1 for pair in continuation(e, ids, v, f)]
    return groups(len(f), pairs)


def network_stats(xyz, faces):
    edges, stars, degree = incident(faces)
    selected = degree != 2
    ids = groups(len(xyz), edges[selected])
    counts = Counter(ids[edges[selected, 0]])
    face_area = np.linalg.norm(np.cross(xyz[faces[:, 1]] - xyz[faces[:, 0]], xyz[faces[:, 2]] - xyz[faces[:, 0]]), axis=1) / 2
    labels = page_labels(xyz, faces)
    areas = np.bincount(labels, weights=face_area)
    return dict(rims=int((degree == 1).sum()), junctions=int((degree > 2).sum()), curve_components=len(counts),
                small_components=sum(n <= 6 for n in counts.values()), edges_in_small=sum(n for n in counts.values() if n <= 6),
                largest_component_edges=max(counts.values(), default=0), pages=len(areas),
                top_page_area_fractions=(np.sort(areas)[::-1][:5] / areas.sum()).tolist())


def removable(v, f, r, pages, scale):
    triangles = v[f]
    area = np.linalg.norm(np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1) / 2
    total = np.bincount(pages, weights=area)
    kept = total[pages] >= max(4 * scale**2, total.max() * .002)
    kept |= pages == total.argmax()
    ids = np.flatnonzero(~kept)
    if not len(ids):
        return ids
    q = np.concatenate((triangles[ids], triangles[ids].mean(axis=1)[:, None]), axis=1)
    s = np.column_stack((r[f[ids]], r[f[ids]].mean(axis=1)))
    dist, field = interpolate(q.reshape(-1, 3), v, f[kept], r)
    error = np.maximum(dist.reshape(-1, 4), abs(s - field.reshape(-1, 4))).max(axis=1)
    order = np.lexsort((ids, total[pages[ids]], error))
    return ids[order[error[order] <= scale]]


def peel_face(face, edges, degree, stars):
    boundary = degree[edges] == 1
    if not boundary.any() or boundary.all():
        return False
    retained_vertices = set(face[np.flatnonzero(~boundary)]) | set(face[(np.flatnonzero(~boundary) + 1) % 3])
    return all(stars[v] == 1 or v in retained_vertices for v in face)


def peel(model, scale):
    v, f, _, _, r = model
    _, idx, degree = incidence(f)
    stars = np.bincount(f.ravel(), minlength=len(v))
    live = np.ones(len(f), bool)
    candidates = removable(v, f, r, page_labels(v, f), scale)
    while True:
        before = live.sum()
        for i in candidates[live[candidates]]:
            if peel_face(f[i], idx[i], degree, stars):
                live[i] = False
                degree[idx[i]] -= 1
                stars[f[i]] -= 1
        if before == live.sum():
            return np.flatnonzero(live)
