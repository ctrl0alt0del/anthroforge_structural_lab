"""Evaluate the official CGAL stages and graph against original material coordinates."""
import argparse
from pathlib import Path

import numpy as np
from inventory import hash_file
from phase0 import load, write_json
from phase1_analyze import opposing_pairs
from phase1_extract import signed_distance, write_ma


def assignment(path, size, count):
    original, target = np.loadtxt(path, dtype=int, ndmin=2).T
    if not np.array_equal(np.sort(original), np.arange(size)):
        raise ValueError(f"Incomplete or duplicate source mapping in {path}")
    if target.min() < 0 or target.max() >= count:
        raise ValueError(f"Invalid destination in {path}")
    return target[np.argsort(original)]


def chord_metrics(points, faces, pairs, distance):
    a, b, wa, wb, lengths = pairs
    thin = lengths <= np.quantile(lengths, .25)
    p = np.einsum("ij,ijk->ik", wa[thin], points[faces[a[thin]]])
    q = np.einsum("ij,ijk->ik", wb[thin], points[faces[b[thin]]])
    ratio = np.linalg.norm(p-q, axis=1) / lengths[thin]
    return float(np.median(ratio)), float(np.mean(distance((p+q)/2) > 1e-9))


def stage_report(path, surface, pairs, distance):
    with path.open() as stream:
        if stream.readline().strip() != "OFF":
            raise ValueError(path)
        count = int(stream.readline().split()[0])
        nodes = np.loadtxt((row for row in stream if row.strip()), max_rows=count, comments="#", ndmin=2)
    mapping = assignment(path.with_suffix(".map"), len(surface.vertices), count)
    ratio, outside = chord_metrics(nodes[mapping], surface.faces, pairs, distance)
    extent = np.linalg.norm(np.ptp(nodes, axis=0)) / np.linalg.norm(surface.extents)
    return dict(step=int(path.stem.split("-")[1]), extent=extent, thin_chord_ratio=ratio,
                midpoint_outside=outside, passes=bool(extent >= .8 and ratio <= .2 and outside <= .05))


def analyze(source, folder):
    surface = load(source)
    distance = signed_distance(surface)
    nodes = np.loadtxt(folder/"centres.xyz", ndmin=2)
    edges = np.loadtxt(folder/"edges.txt", dtype=int, ndmin=2).reshape(-1,2)
    assignment(folder/"source.map", len(surface.vertices), len(nodes))
    signed = distance(nodes)
    write_ma(folder/"result.ma", nodes, np.maximum(-signed,0), edges, [])
    pairs = opposing_pairs(surface)
    stages = [stage_report(p,surface,pairs,distance) for p in folder.glob("stage-*.off")]
    write_json(folder/"analysis.json", dict(source_sha256=hash_file(source)[0], nodes=len(nodes),
               edges=len(edges), outside=int((signed>1e-9).sum()), stages=sorted(stages,key=lambda x:x["step"])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    analyze(args.source, args.folder)
