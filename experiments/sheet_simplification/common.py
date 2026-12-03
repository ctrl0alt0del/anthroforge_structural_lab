"""Shared mesh I/O and geometric primitives for Phase 3.1."""
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/phase4_transfer"))
from archive import case, checked_ma, settings, BASE
from phase1_extract import write_ma
from phase0 import mesh
from intersections import intersection_report
from render import load_ma

BONES = ("scapula", "pelvis")
LEVELS = (.005, .01, .02)
METHODS = ("Cohen", "Vivodtzev", "Hu", "Gueziec")
COMPARISONS = (*METHODS, "Combined")


def incidence(faces):
    directed = faces[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)
    edges, ids, counts = np.unique(np.sort(directed, axis=1), axis=0, return_inverse=True, return_counts=True)
    return edges, ids.reshape(-1, 3), counts


def save(path, xyz, faces, radii):
    edges = incidence(faces)[0]
    write_ma(path, xyz, radii, edges, faces)


def closest(points, xyz, faces):
    import igl
    return igl.point_mesh_squared_distance(points, xyz, faces)


def interpolate(points, xyz, faces, values):
    from trimesh.triangles import points_to_barycentric
    d2, ids, nearest = closest(points, xyz, faces)
    bary = points_to_barycentric(xyz[faces[ids]], nearest, method="cross")
    return np.sqrt(d2), np.einsum("ij,ij->i", bary, values[faces[ids]])


def orient_faces(v, f):
    s = mesh(v, f.copy())
    import trimesh
    trimesh.repair.fix_winding(s)
    return np.asarray(s.faces)


def off(path, xyz, faces):
    with path.open("w", encoding="ascii") as stream:
        stream.write(f"OFF\n{len(xyz)} {len(faces)} 0\n")
        np.savetxt(stream, xyz, fmt="%.17g")
        np.savetxt(stream, faces, fmt="3 %i %i %i")
