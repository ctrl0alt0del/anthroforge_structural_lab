"""Measure matched sheet rims and junctions after suppressing regular degree-two vertices."""
from collections import defaultdict
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree
from common import closest, incidence


def network(faces):
    edges,_,counts = incidence(faces)
    graph = defaultdict(dict)
    for (a,b),n in zip(edges[counts!=2],counts[counts!=2]):
        graph[a][b] = graph[b][a] = int(n)
    anchors = {v for v,adj in graph.items() if len(adj)!=2 or len(set(adj.values()))!=1}
    return graph,anchors


def trace(start, other, graph, stops, visited):
    path = [start,other]
    visited.add(tuple(sorted(path)))
    while path[-1] not in stops and path[-1]!=start:
        v = next(v for v in graph[path[-1]] if v!=path[-2])
        visited.add(tuple(sorted((path[-1],v))))
        path.append(v)
    return np.array(path)


def arcs(faces, xyz):
    graph,anchors = network(faces)
    groups = defaultdict(list)
    visited = set()
    for v in [*sorted(anchors),*sorted(graph)]:
        for w,n in graph[v].items():
            if tuple(sorted((v,w))) in visited:
                continue
            path = trace(v,w,graph,anchors,visited)
            ends = sorted((path[0],path[-1])) if v in anchors else [-1,-1]
            groups[(n,*ends)].append(xyz[path])
    return np.array(sorted(anchors),int),groups


def segment_samples(xyz,lines,spacing):
    p,q = xyz[lines].transpose(1,0,2)
    counts = np.maximum(1,np.ceil(np.linalg.norm(q-p,axis=1)/spacing).astype(int))
    ids = np.repeat(np.arange(len(lines)),counts)
    t = (np.arange(len(ids))-np.repeat(np.cumsum(counts)-counts,counts))/counts[ids]
    return np.vstack((p[ids]+t[:,None]*(q-p)[ids],q))


def directed_lines(xyz,lines,other,edges,spacing):
    if not len(edges) or not len(lines):
        return np.inf if len(lines) else 0.
    samples = segment_samples(xyz,lines,spacing)
    return np.sqrt(closest(samples,other,edges)[0].max())


def arc_distance(a,b,spacing):
    if a.shape==b.shape and (np.array_equal(a,b) or np.array_equal(a,b[::-1])):
        return 0.
    ea = np.column_stack((np.arange(len(a)-1),np.arange(1,len(a))))
    eb = np.column_stack((np.arange(len(b)-1),np.arange(1,len(b))))
    return max(directed_lines(a,ea,b,eb,spacing),directed_lines(b,eb,a,ea,spacing))


def anchor_map(one,two,a,b):
    if len(a)!=len(b):
        return None
    if not len(a):
        return {-1:-1}
    _,ids = cKDTree(one[a]).query(two[b])
    if len(np.unique(ids))!=len(a):
        return None
    return {-1:-1,**dict(zip(b,a[ids]))}


def match_group(a,b,spacing):
    if len(a)!=len(b):
        return np.inf
    matrix = np.array([[arc_distance(x,y,spacing) for y in b] for x in a])
    rows,cols = linear_sum_assignment(matrix)
    return matrix[rows,cols].max()


def match_curves(original, result, spacing):
    a,groups = arcs(original[1],original[0])
    b,candidates = arcs(result[1],result[0])
    mapping = anchor_map(original[0],result[0],a,b)
    if mapping is None or len(groups)!=len(candidates):
        return None
    largest = 0.
    for (kind,i,j),lines in candidates.items():
        key = kind,*sorted((mapping[i],mapping[j]))
        if key not in groups or len(groups[key])!=len(lines):
            return None
        largest = max(largest,match_group(groups[key],lines,spacing))
    return largest
