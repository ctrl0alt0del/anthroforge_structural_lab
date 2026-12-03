"""Check small groups of edge edits and roll back only edits responsible for a crossing."""
import numpy as np
from common import intersection_report, mesh


def faces_of(state):
    return np.array([(u, a, b) for u in sorted(state.live) for a, b in sorted(state.links[u]) if u < a], int)


def commit(state, u, v):
    if v not in state.neighbors[u] or state.cost(u, v) > state.tol or not state.link_ok(u, v):
        return None
    if not state.permitted(u, v) or not state.embedding_ok(u, v):
        return None
    added = state.neighbors[u] - state.neighbors[v] - {v}
    previous = (u, v, tuple(state.links[u]), added, state.q[v].copy())
    state.merge(u, v)
    state.contract(u, v)
    return previous


def undo(state, step):
    u, v, links, added, q = step
    for a, b in links:
        if v not in (a, b):
            state.face((v, a, b), False)
    for w in added:
        state.neighbors[v].remove(w)
        state.neighbors[w].remove(v)
    for a, b in links:
        state.face((u, a, b), True)
    state.q[v] = q
    state.live.add(u)
    state.moves.pop()


def guarded_batch(state, options):
    edits = [edit for u, v in options if (edit := commit(state, u, v)) is not None]
    if not edits:
        return
    if not intersection_report(mesh(state.points, faces_of(state)))["pair_count"]:
        return
    for item in reversed(edits):
        undo(state, item)
    if len(edits) > 1:
        middle = len(options) // 2
        guarded_batch(state, options[:middle])
        guarded_batch(state, options[middle:])


def guarded_passes(state):
    while True:
        old = len(state.live)
        options = state.options()
        for i in range(0, len(options), 96):
            guarded_batch(state, options[i:i + 96])
        if len(state.live) == old:
            return
