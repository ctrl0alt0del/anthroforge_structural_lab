"""Propose terminal regions on the medial complex and prune them by simple vertex deletion."""
from functools import lru_cache

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from model import CASES, CASES_BY_ID, load_ma, specimen
from phase1_extract import edges_of
from phase2_branches import terminal_branches
from phase2_collapse import Complex


def all_edges(model):
    return np.unique(np.sort(np.vstack((edges_of(model[1]),model[2])),axis=1),axis=0)


def network(model):
    edges = all_edges(model)
    a,b = edges.T
    lengths = np.linalg.norm(model[0][a]-model[0][b],axis=1)
    return csr_matrix((np.tile(lengths,2),(np.r_[a,b],np.r_[b,a])),shape=(len(model[0]),)*2)


def attached_region(graph, mapped, path, length):
    inside = np.zeros(len(mapped),bool)
    inside[path[:-1]] = True
    rest = np.unique(mapped[~inside])
    seeds = np.setdiff1d(mapped[inside],rest)
    if not len(seeds) or not len(rest):
        return []
    to_tip = dijkstra(graph,indices=seeds,directed=False,min_only=True)
    to_body = dijkstra(graph,indices=rest,directed=False,min_only=True)
    tip = mapped[path[0]]
    region = (to_tip<to_body) & (to_tip<=length)
    if not region[tip]:
        return []
    return connected_region(graph,region,tip)


def connected_region(graph, allowed, start):
    seen,stack = {int(start)},[start]
    while stack:
        vertex = stack.pop()
        for v in graph.indices[graph.indptr[vertex]:graph.indptr[vertex+1]]:
            if allowed[v] and v not in seen:
                seen.add(int(v))
                stack.append(v)
    return sorted(seen)


def tree_link(neighbors, pairs):
    if not neighbors or len(pairs)!=len(neighbors)-1:
        return False
    adjacent = {v:[] for v in neighbors}
    for a,b in pairs:
        adjacent[a].append(b)
        adjacent[b].append(a)
    seen,stack = set(),[next(iter(neighbors))]
    while stack:
        v = stack.pop()
        if v not in seen:
            seen.add(v)
            stack.extend(adjacent[v])
    return seen==neighbors


def erase(state, v):
    for a,b in tuple(state.links[v]):
        state.face((v,a,b),False)
    for u in state.neighbors[v]:
        state.neighbors[u].remove(v)
    state.neighbors[v].clear()
    state.live.remove(v)


def peel(model, ordered):
    state = Complex(model)
    left = list(ordered)
    while left:
        pending = []
        for v in left:
            if tree_link(state.neighbors[v],state.links[v]):
                erase(state,v)
            else:
                pending.append(v)
        if len(pending)==len(left):
            break
        left = pending
    return sorted(set(ordered)-state.live)


def branch_region(model, graph, mapped, branch):
    path,length = branch["vertices"],branch["length"]
    ids = attached_region(graph,mapped,path,length)
    if len(ids)<2 or len(ids)>.35*len(model[0]):
        return ()
    dist = dijkstra(graph,indices=mapped[path[0]],directed=False)
    removed = peel(model,sorted(ids,key=lambda v:(dist[v],v)))
    if mapped[path[0]] not in removed or len(removed)<.8*len(ids):
        return ()
    return tuple(removed)


@lru_cache(maxsize=10)
def candidates(key):
    case = specimen(key)
    name,variant = CASES_BY_ID[key]
    path = CASES/f"{name}-cgal-{variant}"/"original.ma"
    guide = load_ma(path)
    model = case.model
    graph = network(model)
    mapped = cKDTree(model[0]).query(guide[0])[1]
    length = graph_length(guide)
    branches = terminal_branches(path,np.linalg.norm(case.surface.extents))
    return collect(model,graph,mapped,branches,length)


def graph_length(guide):
    a,b = guide[2].T
    return np.linalg.norm(guide[0][a]-guide[0][b],axis=1).sum()


def collect(model, graph, mapped, branches, total):
    found = []
    for branch in branches:
        if branch["fraction"]<.01 or branch["length"]>.40*total:
            continue
        ids = branch_region(model,graph,mapped,branch)
        if ids:
            found.append((int(branch["vertices"][0]),ids,float(branch["fraction"])))
    return sorted(found,key=lambda item:(len(item[1]),item[0]))
