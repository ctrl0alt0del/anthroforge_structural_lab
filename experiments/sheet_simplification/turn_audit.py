"""Compare the same strokes and material locations before and after corner rounding."""
import numpy as np


def expand(path, chains):
    result = [int(path[0])]
    for a, b in zip(path, path[1:]):
        key = tuple(sorted((a, b)))
        chain = chains.get(key, [(0., key[0]), (1., key[1])])
        forward = chain if a == key[0] else chain[::-1]
        result.extend(int(i) for _, i in forward[1:])
    return np.array(result)


def angles(first, second):
    magnitude = np.linalg.norm(first, axis=1) * np.linalg.norm(second, axis=1)
    cosine = np.sum(first * second, axis=1) / np.maximum(magnitude, 1e-25)
    return np.where(magnitude > 1e-20, np.rad2deg(np.arccos(np.clip(cosine, -1, 1))), 0.)


def interp(points, arc, t):
    return np.column_stack([np.interp(t, arc, col) for col in points.T])


def physical_turns(points, ref, diagonal):
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(ref, axis=0), axis=1))]
    arm = .01 * diagonal
    if arc[-1] <= 2 * arm:
        return 0., 0.
    n = int(np.ceil((arc[-1] - 2 * arm) / (.0025 * diagonal)))
    step = (arc[-1] - 2 * arm) / n
    t = arm + (np.arange(n) + .5) * step
    mid = interp(points, arc, t)
    bends = angles(mid - interp(points, arc, t-arm), interp(points, arc, t+arm) - mid)
    return float(step * (bends > 45).sum()), step * n


def stroke_scores(positions, prefit, paths, chains, diagonal):
    rows = []
    for kind, path, long in paths:
        if not long:
            continue
        ids = expand(path, chains)
        steps = np.diff(positions[ids], axis=0)
        deg = angles(steps[:-1], steps[1:])
        bad, total = physical_turns(positions[ids], prefit[ids], diagonal)
        rows.append(dict(kind=kind, path=ids.tolist(), degrees=deg.tolist(), sharp=int((deg > 45).sum()),
                         acute=int((deg > 90).sum()), bad_length=bad, total_length=total))
    return rows


def summary(rows):
    total = sum(r["total_length"] for r in rows)
    return dict(sharp=sum(r["sharp"] for r in rows), acute=sum(r["acute"] for r in rows),
                sharp_rim=sum(r["sharp"] for r in rows if r["kind"] == "rim"),
                sharp_junction=sum(r["sharp"] for r in rows if r["kind"] == "junction"),
                sharp_length=sum(r["bad_length"] for r in rows) / total if total else 0.)
