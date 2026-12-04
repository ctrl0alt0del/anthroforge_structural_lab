"""Partition native sheets into polygon panels and trace their shared boundary curves."""
from collections import defaultdict

import numpy as np
from cgal_loft.guide import arclength, chains
from charts import boundary, disk_parts
from common import incidence
from phase0 import mesh


def grow(faces, adjacent, pending, first, limit):
    patch = [first]
    frontier = set(adjacent[first]) & pending
    while frontier:
        candidate = min(frontier)
        frontier.remove(candidate)
        rim = boundary(faces[patch + [candidate]])
        if rim is not None and len(rim) <= limit:
            patch.append(candidate)
            pending.remove(candidate)
            frontier.update(set(adjacent[candidate]) & pending)
    return np.asarray(patch)


def domains(xyz, faces, limit):
    if limit == 3:
        return [np.array([i]) for i in range(len(faces))]
    if limit is None:
        return list(disk_parts(xyz, faces, np.arange(len(faces))))
    adjacent = defaultdict(set)
    for a, b in mesh(xyz, faces).face_adjacency:
        adjacent[a].add(b)
        adjacent[b].add(a)
    pending, result = set(range(len(faces))), []
    while pending:
        first = min(pending)
        pending.remove(first)
        result.append(grow(faces, adjacent, pending, first, limit))
    return result


def boundary_curves(faces, parts, required=()):
    owners = defaultdict(list)
    for i, part in enumerate(parts):
        edges, _, counts = incidence(faces[part])
        for edge in edges[counts == 1]:
            owners[tuple(edge)].append(i)
    groups, memberships = defaultdict(list), defaultdict(set)
    for (a, b), ids in owners.items():
        key = tuple(ids)
        groups[key].append((a, b))
        memberships[a].add(key)
        memberships[b].add(key)
    fixed = {v for v, groups_at_v in memberships.items() if len(groups_at_v) > 1}
    return [p for edges in groups.values() for p in chains(edges, fixed.union(required))[0]]


def split_curve(values, arc, lo, hi, tolerance):
    if hi <= lo + 1:
        return [lo, hi]
    t = (arc[lo:hi+1] - arc[lo]) / (arc[hi] - arc[lo])
    difference = values[lo:hi+1] - (values[lo] + t[:, None] * (values[hi] - values[lo]))
    error = np.maximum(np.linalg.norm(difference[:, :3], axis=1), abs(difference[:, 3]))
    pivot = lo + int(error.argmax())
    if error.max() <= tolerance or pivot in (lo, hi):
        return [lo, hi]
    return split_curve(values, arc, lo, pivot, tolerance)[:-1] + split_curve(values, arc, pivot, hi, tolerance)


def curve_weights(curve, values, tolerance):
    arc = arclength(values[curve, :3])
    anchors = split_curve(values[curve], arc, 0, len(curve)-1, tolerance)
    if curve[0] == curve[-1] and len(anchors) < 4:
        anchors = sorted(set(anchors + [len(curve)//3, 2*len(curve)//3]))
    result = {}
    for lo, hi in zip(anchors, anchors[1:]):
        for i in range(lo+1, hi):
            t = (arc[i] - arc[lo]) / (arc[hi] - arc[lo])
            result[curve[i]] = {curve[lo]: 1-t, curve[hi]: t}
    result.update({curve[i]: {curve[i]: 1.} for i in anchors})
    return result
