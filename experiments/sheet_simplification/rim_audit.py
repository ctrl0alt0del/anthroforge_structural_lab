"""Measure curve complexity, attachment and reconstruction topology."""
import json
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from common import ROOT, save
from sheet_curves import network
from rim_graph import runs, chain_graph


def betti(points, faces, radii):
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / "disk.ma"
        save(source, points, faces, radii)
        text = subprocess.check_output([str(ROOT / "build/Release/aflab_homology.exe"), str(source)])
    return json.loads(text)["betti_z2"]


def curve_measure(points):
    edges = np.diff(points, axis=0)
    length = np.linalg.norm(edges, axis=1)
    directions = edges[length > 1e-14] / length[length > 1e-14, None]
    angles = np.arccos(np.clip((directions[:-1] * directions[1:]).sum(axis=1), -1, 1))
    return float(length.sum()), int((angles > np.pi / 4).sum())


def curve_stats(xyz, faces, diagonal):
    paths = runs(network(faces)[0])
    measures = [curve_measure(xyz[path]) for path, _ in paths]
    long = [(s, n) for s, n in measures if s >= .04 * diagonal]
    return dict(length=sum(s for s, _ in measures) / diagonal, long_paths=len(long),
                sharp_turns=sum(n for _, n in long), long_length=sum(s for s, _ in long) / diagonal)


def paired_arcs(v, charts, keep, diag):
    rows = []
    for path, owners in runs(chain_graph([c[1] for c in charts])):
        if len(owners) == 2 or len(path) < 3:
            continue
        before, angles = curve_measure(v[path])
        if before < .04 * diag:
            continue
        new = [i for i in path if i in keep]
        length, turns = curve_measure(v[new])
        rows.append((len(path) - 1, len(new) - 1, angles, turns, before / diag, length / diag))
    return dict(zip(("old_edges", "new_edges", "old_turns", "new_turns", "old_length", "new_length"),
                    np.sum(np.asarray(rows, float).reshape(-1, 6), axis=0).tolist()), paths=len(rows))
