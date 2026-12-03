"""Relax shared polyline controls while retaining sheet connectivity and the existing fit allowance."""
import numpy as np
from common import incidence
from rim_fair import offenders, stroke_update, strokes
from rim_graph import point_contacts
from sheet_curves import network
from turn_audit import angles


def binding(count, records):
    ends = np.repeat(np.arange(count)[:, None], 2, axis=1)
    weight = np.zeros(count)
    for curve in records:
        for path, values in zip(curve["vertices"], curve["weights"]):
            for node, t in zip(path[1:-1], values[1:-1]):
                ends[node] = path[0], path[-1]
                weight[node] = t
    return ends, weight


def traced(reference, faces, diagonal):
    edges, _, degrees = incidence(faces)
    paths = []
    for kind, selected in (("rim", degrees == 1), ("junction", degrees > 2)):
        for path in strokes(reference, edges[selected]):
            length = np.linalg.norm(np.diff(reference[path], axis=0), axis=1).sum()
            paths.append((kind, path, bool(length >= .04 * diagonal)))
    return paths


def control_chains(paths, curves):
    ids = {v for c in curves for v in c["controls"]}
    return [np.array([v for v in path if v in ids], int) for _, path, _ in paths]


def laplacian(points, paths, width, movable):
    total, counts = np.zeros_like(points), np.zeros(len(points), int)
    for path in paths:
        if len(path) < 3:
            continue
        closed = path[0] == path[-1]
        padded = np.r_[path[-2], path, path[1]] if closed else path
        shifts = stroke_update(points[padded], width)
        ids = padded[1:-1]
        if closed:
            shifts, ids = shifts[:-1], ids[:-1]
        np.add.at(total, ids, shifts)
        np.add.at(counts, ids, 1)
    total[~movable] = 0
    return total / np.maximum(counts, 1)[:, None]


def turn_limits(old, chains):
    triples = []
    for path in chains:
        if len(path) < 3:
            continue
        ids = np.r_[path[-2], path] if path[0] == path[-1] else path
        triples.extend(zip(ids, ids[1:], ids[2:]))
    tris = np.asarray(triples, int).reshape(-1, 3)
    a, b, c = old[tris].transpose(1, 0, 2)
    return tris, np.maximum(90., angles(b-a, c-b)) + 1e-6


def worsening(points, limits):
    tris, caps = limits
    a, b, c = points[tris].transpose(1, 0, 2)
    return tris[angles(b-a, c-b) > caps].ravel()


def admissible(old, proposed, reference, faces, ends, allowance, limits):
    distant = np.flatnonzero(np.linalg.norm(proposed - reference, axis=1) > allowance + 2e-13)
    defects = np.union1d(distant, worsening(proposed, limits))
    if not len(defects):
        defects = offenders(reference, proposed, faces)
    if not len(defects):
        defects = offenders(old, proposed, faces)
    return np.unique(ends[defects]) if len(defects) else np.empty(0, int)


def apply_step(points, delta, fields, reference, original, faces, limit, limits):
    ends, t = fields
    scales = np.ones(len(points))
    for _ in range(64):
        step = scales[:, None] * delta
        trial = points + (1 - t[:, None]) * step[ends[:, 0]] + t[:, None] * step[ends[:, 1]]
        bad = admissible(original, trial, reference, faces, ends, limit, limits)
        if not len(bad):
            return trial
        scales[bad] *= .5
        scales[scales < .015] = 0
    return points


def regular_controls(points, faces):
    graph, anchors = network(faces)
    eligible = set(graph) - anchors - point_contacts(faces)
    movable = np.zeros(len(points), bool)
    movable[list(eligible)] = True
    return movable


def sharp_controls(points, chains):
    active = np.zeros(len(points), bool)
    for path in chains:
        if len(path) < 3:
            continue
        ids = np.r_[path[-2], path, path[1]] if path[0] == path[-1] else path
        segments = np.diff(points[ids], axis=0)
        turns = angles(segments[:-1], segments[1:])
        active[ids[1:-1][turns > 38]] = True
    return active


def relax(source, reference, records, traces, diagonal):
    v, faces = source[:2]
    fields = binding(len(v), records)
    movable = regular_controls(v, faces)
    chains = control_chains(traces, records)
    limits = turn_limits(v, chains)
    points = v.copy()
    for width in (.018, .032, .05, .032, .018) * 2:
        mask = movable & sharp_controls(points, chains)
        delta = .8 * laplacian(points, chains, width * diagonal, mask)
        points = apply_step(points, delta, fields, reference, v, faces, .015 * diagonal, limits)
    return points
