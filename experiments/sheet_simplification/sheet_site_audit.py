"""Score the four archived locations after simplification, in their original coordinate frame."""
import numpy as np
from scipy.spatial import cKDTree
from common import incidence
from seam_relax import guide
from seam_study import sample
from sheet_strokes import continuous_paths


def wire_samples(model, step):
    xyz, faces = model[:2]
    edges, _, degree = incidence(faces)
    return np.vstack([sample(xyz[e], step) for e in edges[degree != 2]])


def consecutive(path, stroke):
    seq = list(stroke)
    if seq[0] == seq[-1]:
        seq += seq[1:]
    return any(seq[i:i + len(path)] in (path, path[::-1]) for i in range(len(seq)))


def between(samples, a, b, closed):
    i, j = [int(np.argmin(np.linalg.norm(samples - p, axis=1))) for p in (a, b)]
    if i < j:
        return samples[i:j + 1]
    if j < i and closed:
        return np.vstack((samples[i:], samples[1:j + 1]))
    return None


def match(reference, candidates, diagonal):
    old = cKDTree(reference)
    best = None
    for line, closed in candidates:
        for oriented in (line, line[::-1]):
            part = between(oriented, reference[0], reference[-1], closed)
            if part is None:
                continue
            ends = np.linalg.norm(part[[0, -1]] - reference[[0, -1]], axis=1).max()
            error = max(ends, old.query(part)[0].max(), cKDTree(part).query(reference)[0].max())
            if best is None or error < best[0]:
                best = error, part
    return best if best is not None and best[0] <= .05 * diagonal else None


def shape_stats(line, guide_tree, diagonal):
    length = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
    chord = np.linalg.norm(line[-1] - line[0])
    return dict(height=float(guide_tree.query(line)[0].max() / diagonal), excess=float((length - chord) / diagonal))


def site_score(previous, site, old, new, strokes, candidates, diagonal):
    target = guide(previous[0], site, np.linspace(0, 1, 1025))
    reference = sample(previous[0][site["path"]], .0004 * diagonal)
    traced = any(consecutive(site["path"], s) for s in strokes)
    found = match(reference, candidates, diagonal)
    tree = cKDTree(target)
    return dict(previous=float(old.query(target)[0].max() / diagonal), result=float(new.query(target)[0].max() / diagonal),
                traced_whole=traced, path_before=shape_stats(reference, tree, diagonal),
                path_after=shape_stats(found[1], tree, diagonal) if found else None,
                match_error=float(found[0] / diagonal) if found else None)


def scores(previous, result, marks, diagonal):
    step = .0004 * diagonal
    old = cKDTree(wire_samples(previous, step))
    new = cKDTree(wire_samples(result, step))
    strokes = continuous_paths(*previous[:2])
    candidates = [(sample(result[0][s], step), s[0] == s[-1]) for s in continuous_paths(*result[:2])]
    return {s["name"]:site_score(previous, s, old, new, strokes, candidates, diagonal) for s in marks["sites"]}
