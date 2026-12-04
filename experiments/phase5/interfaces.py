"""Carry classified source seams into the fit and measure the two projected attachment curves."""
import numpy as np
from common import closest
from parameters import geometry


def seams(source, ids):
    adjacency = source.face_adjacency
    mask = ids[adjacency[:,0]] != ids[adjacency[:,1]]
    pairs = np.sort(ids[adjacency[mask]], axis=1)
    for pair in np.unique(pairs, axis=0):
        yield pair, source.face_adjacency_edges[mask][np.all(pairs == pair, axis=1)]


def interface(ctx, regions, pair, edges):
    _, source, original, _, _ = ctx
    curves, candidates = [], []
    samples = source.vertices[np.unique(edges)]
    for rid in pair:
        region = next(r for r in regions if r["region"] == rid)
        if region["preview"] is None:
            return dict(status="missing adjacent primitive")
        p = region["candidates"][region["preview"]]["primitive"]
        body = geometry(p,source,original)[0]
        curves.append(closest(samples, body.vertices, body.faces)[2])
        candidates.append(p["family"])
    gaps = np.linalg.norm(curves[0]-curves[1],axis=1)/np.linalg.norm(source.extents)
    return dict(status="independent fits · unfused", candidates=candidates, max_gap=float(gaps.max()), p95_gap=float(np.quantile(gaps,.95)))


def interfaces(ctx, regions):
    _, source, _, fields, _ = ctx
    return [dict(regions=pair.tolist(), source_edges=edges.tolist(), **interface(ctx,regions,pair,edges))
            for pair,edges in seams(source,fields["region"])]
