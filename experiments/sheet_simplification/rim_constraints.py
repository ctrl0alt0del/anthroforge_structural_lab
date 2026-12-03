"""Avoid merging distinct boundary paths into the same indexed edge."""
import numpy as np
from rim_graph import chain_graph, runs


def segments(path, keep):
    idx = np.flatnonzero(np.isin(path, list(keep)))
    for a, b in zip(idx, idx[1:]):
        yield path[a:b + 1]


def split_collisions(paths, keep):
    previous = {}
    extra = set()
    for path in paths:
        for sub in segments(path, keep):
            key = tuple(sorted((sub[0], sub[-1])))
            if key in previous:
                for section in (sub, previous[key]):
                    if len(section) > 2:
                        extra.add(section[len(section) // 2])
            previous[key] = sub
    return extra


def distinct_curves(charts, keep):
    paths = [ids for ids, _ in runs(chain_graph([loop for _, loop in charts]))]
    while True:
        extra = split_collisions(paths, keep) - keep
        if not extra:
            return keep
        keep.update(extra)
