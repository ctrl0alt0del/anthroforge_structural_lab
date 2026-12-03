"""Grow source-indexed disks without crossing open rims or multi-page junctions."""
from collections import defaultdict, deque
import numpy as np
from rim_prune import incident


def chart_tables(f):
    edges, stars, degree = incident(f)
    mapping = {tuple(e): i for i, e in enumerate(edges)}
    ids = np.array([[mapping[tuple(sorted((a, b)))] for a, b in zip(face, np.roll(face, -1))] for face in f])
    neighbors = [[] for _ in f]
    for a, b in (pair for pair in stars if len(pair) == 2):
        neighbors[a].append(b)
        neighbors[b].append(a)
    return edges, degree, ids, neighbors


def appendable(face, side, verts, rim, degree):
    shared = [i for i in side if i in rim]
    if len(shared) not in (1, 2) or any(degree[i] != 2 for i in shared):
        return False
    return len(verts.intersection(face)) == len(shared) + 1


def grow(seed, f, degree, ids, neighbors, available):
    available.remove(seed)
    used, verts, rim = [seed], set(f[seed]), set(ids[seed])
    pending = deque(sorted(neighbors[seed]))
    while pending:
        i = pending.popleft()
        if i not in available or not appendable(f[i], ids[i], verts, rim, degree):
            continue
        available.remove(i)
        used.append(i)
        verts.update(f[i])
        rim.symmetric_difference_update(ids[i])
        pending.extend(sorted(neighbors[i]))
    return np.array(used), rim


def boundary(edges):
    graph = defaultdict(list)
    for a, b in edges:
        graph[a].append(b)
        graph[b].append(a)
    if not graph or any(len(x) != 2 for x in graph.values()):
        raise ValueError("Chart boundary is not a simple cycle")
    return ordered_cycle(graph)


def ordered_cycle(graph):
    start = min(graph)
    loop = [start, min(graph[start])]
    while True:
        v = next(a for a in graph[loop[-1]] if a != loop[-2])
        if v == loop[0]:
            break
        loop.append(v)
    if len(loop) != len(graph):
        raise ValueError("Chart has more than one boundary")
    return np.array(loop)


def disks(xyz, faces):
    edges, degree, ids, neighbors = chart_tables(faces)
    tri = xyz[faces]
    areas = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    available = set(range(len(faces)))
    result = []
    for seed in np.argsort(-areas, kind="stable"):
        if seed in available:
            chosen, rim = grow(seed, faces, degree, ids, neighbors, available)
            result.append((chosen, boundary(edges[sorted(rim)])))
    return result
