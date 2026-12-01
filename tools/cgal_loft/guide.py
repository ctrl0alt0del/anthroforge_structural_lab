"""Turn every CGAL edge into an oriented station path, including closed cycles."""
from collections import defaultdict
import numpy as np


def unit(vector):
    length = np.linalg.norm(vector)
    if length < 1e-12:
        raise ValueError("Undefined guide direction")
    return vector / length


def walk(start, neighbor, adjacency, remaining, stops=()):
    chain = [start, neighbor]
    remaining.remove(tuple(sorted(chain)))
    while chain[-1] != start and chain[-1] not in stops and len(adjacency[chain[-1]]) == 2:
        after = next(i for i in adjacency[chain[-1]] if i != chain[-2])
        remaining.remove(tuple(sorted((chain[-1], after))))
        chain.append(after)
    return chain


def chains(edges, stops=()):
    remaining = {tuple(sorted(map(int, pair))) for pair in edges}
    adjacency = defaultdict(set)
    for a, b in remaining:
        adjacency[a].add(b)
        adjacency[b].add(a)
    paths = []
    for start in sorted(i for i in adjacency if len(adjacency[i]) != 2 or i in stops):
        for neighbor in sorted(adjacency[start]):
            if tuple(sorted((start, neighbor))) in remaining:
                paths.append(walk(start, neighbor, adjacency, remaining, stops))
    while remaining:
        paths.append(walk(*min(remaining), adjacency, remaining))
    return paths, {i for i in adjacency if len(adjacency[i]) == 1}


def arclength(points):
    return np.r_[0., np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]


def at(points, distance, position):
    return np.stack([np.interp(position, distance, xyz) for xyz in points.T], axis=-1)


def extension(points, cloud):
    length = arclength(points)
    direction = unit(points[0] - at(points, length, min(.04, length[-1])))
    advance = np.max((cloud - points[0]) @ direction, initial=0.)
    return points[0] + max(0., advance - .001) * direction


def guide(ids, nodes, leaves, surface, mapping):
    points = nodes[ids]
    keep = np.r_[True, np.linalg.norm(np.diff(points, axis=0), axis=1) > 1e-10]
    points = points[keep]
    if len(points) < 2:
        raise ValueError("Coincident branch")
    start, end = points[0], points[-1]
    if ids[0] in leaves:
        start = extension(points, surface[mapping == ids[0]])
    if ids[-1] in leaves:
        end = extension(points[::-1], surface[mapping == ids[-1]])
    result = np.vstack((start, points, end))
    return result[np.r_[True, np.linalg.norm(np.diff(result, axis=0), axis=1) > 1e-10]]


def stations(points, density, closed):
    distance = arclength(points)
    length = distance[-1]
    intervals = max(6 if closed else 2, int(np.ceil(length*density)))
    positions = np.linspace(0., length, intervals if closed else intervals+1, endpoint=not closed)
    delta = min(.035, length/4)
    before, after = positions-delta, positions+delta
    if closed:
        before, after = before % length, after % length
    centers = at(points, distance, positions)
    tangents = at(points, distance, after) - at(points, distance, before)
    return zip(centers, map(unit, tangents))


def frame(normal):
    axis = np.eye(3)[np.argmin(np.abs(normal))]
    u = unit(np.cross(axis, normal))
    return np.array([u, np.cross(normal, u)])
