"""Fair long native rim and junction strokes with bounded 3D motion and collision checks."""
from collections import defaultdict
import numpy as np
from common import incidence, intersection_report, mesh
from rim_audit import curve_measure


def pair_directions(v, center, neighbors):
    if len(neighbors) == 2:
        return [(neighbors[0], neighbors[1])]
    directions = v[neighbors] - v[center]
    directions /= np.linalg.norm(directions, axis=1)[:, None]
    i, j = np.triu_indices(len(neighbors), 1)
    cosine = (directions[i] * directions[j]).sum(axis=1)
    used, pairs = set(), []
    for k in np.argsort(cosine, kind="stable"):
        a, b = neighbors[i[k]], neighbors[j[k]]
        if cosine[k] < -.25 and a not in used and b not in used:
            pairs.append((a, b))
            used.update((a, b))
    return pairs


def follow(a, b, links, seen):
    path = [a, b]
    seen.add(tuple(sorted((a, b))))
    while (a, b) in links:
        a, b = b, links[a, b]
        edge = tuple(sorted((a, b)))
        if edge in seen:
            break
        path.append(b)
        seen.add(edge)
    return np.array(path)


def strokes(v, edges):
    neighbors = defaultdict(list)
    for a, b in edges:
        neighbors[a].append(b)
        neighbors[b].append(a)
    links = {}
    for center, adj in neighbors.items():
        for a, b in pair_directions(v, center, adj):
            links[a, center] = b
            links[b, center] = a
    tips = [(c, w) for c, adj in neighbors.items() for w in adj if (w, c) not in links]
    seen = set()
    return [follow(a, b, links, seen) for a, b in [*tips, *edges] if tuple(sorted((a, b))) not in seen]


def native_strokes(v, f, diag):
    edges, _, degree = incidence(f)
    paths = [p for selected in (degree == 1, degree > 2) for p in strokes(v, edges[selected])]
    return [p for p in paths if len(p) > 2 and curve_measure(v[p])[0] >= .04 * diag]


def stroke_update(points, span):
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    left = np.maximum(arc[1:-1] - span, 0)
    right = np.minimum(arc[1:-1] + span, arc[-1])
    a = np.column_stack([np.interp(left, arc, k) for k in points.T])
    b = np.column_stack([np.interp(right, arc, k) for k in points.T])
    weight = (arc[1:-1] - left) / np.maximum(right - left, 1e-15)
    return a + (b - a) * weight[:, None] - points[1:-1]


def displacement(v, paths, scale):
    move = np.zeros_like(v)
    count = np.zeros(len(v), int)
    ends = set()
    for path in paths:
        if path[0] != path[-1]:
            ends.update((path[0], path[-1]))
        np.add.at(move, path[1:-1], stroke_update(v[path], scale))
        np.add.at(count, path[1:-1], 1)
    move[count != 1] = 0
    move[list(ends)] = 0
    return move


def offenders(v, new, faces):
    before = v[faces]
    after = new[faces]
    cross = lambda t: np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    normals = cross(before)
    bad = (normals * cross(after)).sum(axis=1) <= 1e-7 * (normals * normals).sum(axis=1)
    if bad.any():
        return np.unique(faces[bad])
    report = intersection_report(mesh(new, faces))
    return np.unique(faces[np.asarray(report["examples"], int).ravel()]) if report["pair_count"] else np.empty(0, int)


def safe_move(v, trial, faces):
    while True:
        ids = offenders(v, trial, faces)
        if not len(ids):
            return trial
        if np.array_equal(v[ids], trial[ids]):
            raise ValueError("Collision in input to curve fairing")
        trial[ids] = v[ids]


def smooth(v, f, scale, diag):
    paths = native_strokes(v, f, diag)
    points = v.copy()
    for _ in range(4):
        proposed = points + .7 * displacement(points, paths, 1.3 * scale)
        travel = proposed - v
        fraction = np.minimum(1, .45 * scale / np.maximum(1e-15, np.linalg.norm(travel, axis=1)))
        points = safe_move(points, v + travel * fraction[:, None], f)
    before = [curve_measure(v[p]) for p in paths]
    after = [curve_measure(points[p]) for p in paths]
    return points, dict(paths=len(paths), before_turns=sum(t for _, t in before), after_turns=sum(t for _, t in after),
                       before_length=sum(s for s, _ in before) / diag, after_length=sum(s for s, _ in after) / diag,
                       moved=int(np.any(points != v, axis=1).sum()), max_travel=float(np.linalg.norm(points - v, axis=1).max() / diag))
