"""Trace a shared sheet's continuous outlines, including rim-to-junction transitions."""
from collections import defaultdict
from itertools import combinations
import numpy as np
from common import incidence
from detail_curves import path_record
from patches import manifold_patches
from rim_fair import follow
from rim_graph import point_contacts


def edge_owners(faces):
    labels = np.zeros(len(faces),int)
    for i,part in enumerate(manifold_patches(faces)):
        labels[part] = i
    edges,idx,n = incidence(faces)
    owners = defaultdict(set)
    for i,j in zip(idx.ravel(),np.repeat(labels,3)):
        if n[i]!=2:
            owners[tuple(edges[i])].add(int(j))
    return owners


def pairings(center, neighbors, points, owners):
    if len(neighbors)==2:
        return [tuple(neighbors)]
    ranks = defaultdict(list)
    for a,b in combinations(neighbors,2):
        shared = owners[tuple(sorted((center,a)))] & owners[tuple(sorted((center,b)))]
        if shared:
            left, right = points[a] - points[center], points[b] - points[center]
            score = -(left @ right) / max(1e-30, np.linalg.norm(left) * np.linalg.norm(right))
            ranks[a].append((score,b))
            ranks[b].append((score,a))
    best = {a:clear_choice(items) for a,items in ranks.items()}
    return [(a,b) for a,b in best.items() if b is not None and a<b and best.get(b)==a]


def clear_choice(items):
    ranked = sorted(items,reverse=True)
    score,b = ranked[0]
    runner_up = ranked[1][0] if len(ranked)>1 else -1.
    return b if score>.25 and score-runner_up>.1 else None


def continuous_paths(points, faces):
    owners = edge_owners(faces)
    contacts = point_contacts(faces)
    adjacent = defaultdict(list)
    for a,b in sorted(owners):
        adjacent[a].append(b)
        adjacent[b].append(a)
    links = {}
    for v,near in adjacent.items():
        for a,b in ([] if v in contacts else pairings(v,near,points,owners)):
            links[a,v],links[b,v] = b,a
    tips = [(v,w) for v,near in adjacent.items() for w in near if (w,v) not in links]
    used = set()
    return [follow(a,b,links,used) for a,b in [*tips,*sorted(owners)] if tuple(sorted((a,b))) not in used]


def intervals(path, fixed):
    cuts = {0,len(path)-1} | {i for i,v in enumerate(path) if v in fixed}
    if path[0]==path[-1]:
        cuts.update((len(path)//3,2*len(path)//3))
    cuts = sorted(cuts)
    return [path[a:b+1] for a,b in zip(cuts,cuts[1:]) if a<b]


def record(parts, degree):
    item = path_record(parts, None)
    item["incidence"] = [[degree[tuple(sorted((a, b)))] for a, b in zip(p, p[1:])] for p, _ in parts]
    return item
