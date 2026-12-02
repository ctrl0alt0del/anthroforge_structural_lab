"""Frozen face labels, source correspondence and principal coordinates."""
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "experiments/phase3"), str(ROOT / "tools")]
from benchmark_cgal_loft import inputs as graph_files
from inventory import hash_file
from dimensional_regions import BASE, manifest, source, voted
from phase0 import mesh
from phase1_cgal_results import assignment
from render import load_ma

ROT = Rotation.from_rotvec([.41, -.87, .29]).as_matrix()
SHIFT = np.array([.8, -.2, .46])


def graph_data(info, surface):
    if "cgal_ma_sha256" in info:
        _, root, _ = graph_files(info["specimen"])
        nodes = np.loadtxt(root/"centres.xyz", ndmin=2)
        edges = np.loadtxt(root/"edges.txt", dtype=int, ndmin=2)
        mapping = assignment(root/"source.map", len(surface.vertices), len(nodes))
        return nodes, edges, mapping
    path = ROOT / info["medial"].replace(chr(92), "/")
    if hash_file(path)[0] != info["medial_sha256"]:
        raise ValueError(f"Changed control guide {path}")
    nodes, _, edges, _, _ = load_ma(path)
    return nodes, edges, cKDTree(nodes).query(surface.vertices)[1]


def node_regions(surface, region, mapping, nodes):
    from sheets import closest_faces
    bins = int(region.max()+1)
    keys = mapping[surface.faces]*bins + region[:, None]
    weight = np.repeat(surface.area_faces/3, 3)
    votes = np.bincount(keys.ravel(), weights=weight, minlength=len(nodes)*bins).reshape(len(nodes), bins)
    labels = votes.argmax(axis=1)
    empty = votes.max(axis=1)==0
    if empty.any():
        labels[empty] = region[closest_faces(surface,nodes[empty])]
    return labels


def transformed(surface):
    return mesh(surface.vertices @ ROT.T + SHIFT, surface.faces)


def principal(surface, face_ids):
    triangles = surface.triangles[face_ids]
    weight = surface.area_faces[face_ids]
    weight = weight / weight.sum()
    center = weight @ triangles.mean(axis=1)
    x = triangles - center
    sums = x.sum(axis=1)
    cov = (np.einsum("i,ijk,ijl->kl", weight, x, x) + (sums.T*weight)@sums)/12
    eig, basis = np.linalg.eigh(cov)
    return center, eig[::-1], basis[:, ::-1]


def save_chart(out, tag, **arrays):
    np.savez_compressed(out/(tag+".npz"), **arrays)
    return tag


def crossed(vertices, faces):
    from intersections import intersection_report
    return int(intersection_report(mesh(vertices, faces))["pair_count"])


def p95(values):
    return float(np.quantile(values, .95))


def span(points):
    """Twice the farthest distance from the vertex centroid, invariant to pose."""
    return 2*float(np.linalg.norm(points-points.mean(axis=0),axis=1).max())
