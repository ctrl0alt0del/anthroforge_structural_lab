"""Coarsen the singular network before fitting disk interiors."""
from collections import defaultdict
import numpy as np
from common import incidence
from contractions import Vivodtzev, connected_link
from rim_safe import guarded_passes, faces_of
from sheet_curves import trace


def pure_after(state, u, v):
    faces = [e for e in state.links[u] | state.links[v] if u not in e and v not in e]
    return bool(faces) and (state.neighbors[u] | state.neighbors[v]) - {u, v} == {w for e in faces for w in e}


def point_contacts(faces):
    links = defaultdict(lambda: defaultdict(set))
    for a, b, c in faces:
        for x, y, z in ((a, b, c), (b, c, a), (c, a, b)):
            links[x][y].add(z)
            links[x][z].add(y)
    return {v for v, link in links.items() if not connected_link(link)}


class NetworkCollapse(Vivodtzev):
    def cost(self, u, v):
        distance = np.linalg.norm(self.points[u] - self.points[v], axis=-1)
        shape = super().cost(u, v)
        return np.maximum.reduce([distance * .65, shape * .5, abs(self.radii[u] - self.radii[v])])

    def permitted(self, u, v):
        edge_star = [e for e in self.links[u] if v in e]
        if len(edge_star) == 2:
            return False
        return pure_after(self, u, v)


def coarsen(path, model, ids, scale):
    pts, faces, _, _, r = model
    vertices, index = np.unique(faces[ids], return_inverse=True)
    trimmed = pts[vertices], index.reshape(-1, 3), [], [], r[vertices]
    state = NetworkCollapse(trimmed, scale, set())
    guarded_passes(state)
    state.save(path)
    return vertices[sorted(state.live)]


class FixedCurves(Vivodtzev):
    def cost(self, u, v):
        return np.maximum(super().cost(u, v), abs(self.radii[u] - self.radii[v]))

    def permitted(self, u, v):
        return u not in self.locked and pure_after(self, u, v)


def reduce_fill(points, faces, radii, tol):
    edges, _, degree = incidence(faces)
    fixed = set(edges[degree != 2].ravel()) | point_contacts(faces)
    state = FixedCurves((points, faces, [], [], radii), tol, fixed)
    guarded_passes(state)
    tri = faces_of(state)
    final, _, valence = incidence(tri)
    if dict(zip(map(tuple, edges[degree != 2]), degree[degree != 2])) != dict(zip(map(tuple, final[valence != 2]), valence[valence != 2])):
        raise ValueError("Interior retriangulation changed a rim or junction")
    ids, index = np.unique(tri, return_inverse=True)
    return points[ids], index.reshape(-1, 3), radii[ids], ids


def chain_graph(boundaries):
    edge_patches = defaultdict(list)
    for i, loop in enumerate(boundaries):
        for a, b in zip(loop, np.roll(loop, -1)):
            edge_patches[tuple(sorted((a, b)))].append(i)
    graph = defaultdict(dict)
    for (a, b), patches in edge_patches.items():
        graph[a][b] = graph[b][a] = tuple(patches)
    return graph


def runs(graph):
    stops = {v for v, e in graph.items() if len(e) != 2 or len(set(e.values())) != 1}
    used = set()
    for v in [*sorted(stops), *sorted(graph)]:
        for w in sorted(graph[v]):
            if tuple(sorted((v, w))) not in used:
                yield trace(v, w, graph, stops, used), graph[v][w]


def deviation(xyz, ids):
    p = xyz[ids]
    edge = p[-1] - p[0]
    t = np.clip(((p - p[0]) @ edge) / max(edge @ edge, 1e-30), 0, 1)
    return np.linalg.norm(p - p[0] - t[:, None] * edge, axis=1)


def simplify_path(xyz, path, tolerance):
    keep = {path[0], path[-1]}
    pending = [path]
    while pending:
        ids = pending.pop()
        if len(ids) <= 2:
            continue
        distances = deviation(xyz, ids)
        i = int(np.argmax(distances))
        if distances[i] > tolerance:
            keep.add(ids[i])
            pending.extend((ids[:i + 1], ids[i:]))
    return keep


def controls(xyz, r, boundaries, tol):
    features = np.column_stack((xyz, r))
    keep = set()
    used = set()
    for ids, _ in runs(chain_graph(boundaries)):
        key = tuple(sorted((ids[0], ids[-1])))
        points = simplify_path(features, ids, tol)
        if key[0] == key[1]:
            points.update(ids[[len(ids) // 3, 2 * len(ids) // 3]])
        elif len(points) == 2 and key in used and len(ids) > 2:
            points.add(ids[len(ids) // 2])
        keep.update(points)
        used.add(key)
    return add_chart_corners(xyz, boundaries, keep)


def add_chart_corners(xyz, boundaries, keep):
    for loop in boundaries:
        while len(keep.intersection(loop)) < min(3, len(loop)):
            selected = np.array([i for i in loop if i in keep], int)
            d = np.linalg.norm(xyz[loop, None] - xyz[selected], axis=2).min(axis=1) if len(selected) else np.ones(len(loop))
            keep.add(loop[np.argmax(d)])
    return keep
