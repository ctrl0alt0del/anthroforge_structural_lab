"""Round regular sheet corners with locally tessellated quadratic Bézier arcs."""
from dataclasses import dataclass
import numpy as np
from common import incidence
from rim_fair import offenders
from rim_graph import point_contacts


@dataclass
class RoundMesh:
    faces: np.ndarray
    blend: np.ndarray
    source: np.ndarray
    chains: dict


def initial(count, faces):
    return RoundMesh(faces, np.eye(count), np.eye(count), {})


def corners(points, faces):
    edges, _, n = incidence(faces)
    adj = {}
    for (a, b), k in zip(edges[n != 2], n[n != 2]):
        adj.setdefault(a, []).append((b, k))
        adj.setdefault(b, []).append((a, k))
    pinned = point_contacts(faces)
    for v, links in adj.items():
        if v in pinned or len(links) != 2 or links[0][1] != links[1][1]:
            continue
        a, b = (s for s, _ in links)
        lengths, theta = corner_shape(points[[a, v, b]])
        if min(lengths) > 1e-10 and theta > 35:
            yield -theta * min(lengths), int(v), int(a), int(b), theta, min(lengths)


def corner_shape(points):
    sides = np.diff(points, axis=0)
    lengths = np.linalg.norm(sides, axis=1)
    unit = sides / np.maximum(lengths[:, None], 1e-20)
    angle = np.rad2deg(np.arccos(np.clip(unit[0] @ unit[1], -1, 1)))
    return lengths, float(angle)


def split_edge(faces, a, b, new):
    selected = np.any(faces == a, axis=1) & np.any(faces == b, axis=1)
    if not selected.any():
        raise ValueError("Missing incident face for a fillet")
    first, second = faces[selected].copy(), faces[selected].copy()
    first[first == b] = new
    second[second == a] = new
    return np.vstack((faces[~selected], first, second))


def insert_vertex(state, ends, t, geo):
    a, b = ends
    edge = tuple(sorted(ends))
    pos = t if a == edge[0] else 1 - t
    chain = state.chains.get(edge, [(0., edge[0]), (1., edge[1])])
    slot = next(i for i in range(1, len(chain)) if chain[i][0] > pos)
    idx = len(state.blend)
    state.faces = split_edge(state.faces, chain[slot-1][1], chain[slot][1], idx)
    base = np.zeros(state.source.shape[1])
    base[[a, b]] = [1 - t, t]
    state.source = np.vstack((state.source, base))
    state.blend = np.vstack((state.blend, geo))
    state.chains[edge] = [*chain[:slot], (pos, idx), *chain[slot:]]


def bezier_weights(count, triple, trim, u):
    # Endpoint weights on the incoming and outgoing segments.
    left, right = (1-u)**2 * trim[0], u*u * trim[1]
    row = np.zeros(count)
    row[list(triple)] = [left, 1-left-right, right]
    return row


def proposal(state, triple, trim, steps):
    trial = RoundMesh(state.faces, state.blend.copy(), state.source, state.chains.copy())
    a, v, b = triple
    for u in np.linspace(0., 1., steps + 1):
        row = bezier_weights(state.source.shape[1], triple, trim, u)
        if u == .5:
            trial.blend[v] = row
        elif u < .5:
            insert_vertex(trial, (v, a), (1-2*u)*trim[0], row)
        else:
            insert_vertex(trial, (v, b), (2*u-1)*trim[1], row)
    return trial


def conflict(trial, cage, before, limit):
    actual = trial.blend @ cage
    reference = trial.source @ before
    if np.linalg.norm(actual[:, :3] - reference[:, :3], axis=1).max() > limit + 2e-13:
        return "position allowance"
    if np.abs(actual[:, 3] - reference[:, 3]).max() > limit + 2e-13:
        return "radius allowance"
    if len(offenders(reference[:, :3], actual[:, :3], trial.faces)):
        return "face orientation or intersection"
    return ""


def try_fillet(state, cage, before, diagonal, item):
    _, v, a, b, theta, short = item
    lengths = np.linalg.norm(cage[[a,b], :3] - cage[v, :3], axis=1)
    width = min(.024 * diagonal, .45 * short)
    reasons = []
    for scale in (1., .5, .25):
        if scale * width < .0015 * diagonal:
            break
        trim = width * scale / lengths
        trial = proposal(state, (a,v,b), trim, 4 if theta >= 75 else 2)
        reason = conflict(trial, cage, before, .015 * diagonal)
        if not reason:
            return trial, dict(center=v, sides=[a,b], trim=trim.tolist(), angle=theta)
        reasons.append(reason)
    return state, dict(center=v, reasons=sorted(set(reasons)) or ["below minimum trim length"])


def rounded(cage, before, faces, diagonal):
    state = initial(len(cage), faces)
    decisions = []
    for item in sorted(corners(cage[:, :3], faces)):
        state, decision = try_fillet(state, cage, before, diagonal, item)
        decisions.append(decision)
    return state, decisions
