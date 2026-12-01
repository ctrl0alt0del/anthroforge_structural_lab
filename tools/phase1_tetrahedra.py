"""MeshPy/TetGen tetrahedralization in the input frame for MATTopo."""
import argparse
from pathlib import Path

import meshio
import numpy as np
from meshpy import tet
from phase0 import load, write_json
from inventory import hash_file


def tetrahedralize(surface, options):
    plc = tet.MeshInfo()
    plc.set_points(surface.vertices.tolist())
    plc.set_facets(surface.faces.tolist())
    result = tet.build(plc, options=tet.Options(options))
    return np.asarray(result.points), np.asarray(result.elements)


def boundary(cells):
    faces = np.concatenate([cells[:, ids] for ids in ([0, 1, 2], [0, 1, 3], [0, 2, 3], [1, 2, 3])])
    unique, counts = np.unique(np.sort(faces, axis=1), axis=0, return_counts=True)
    return unique[counts == 1]


def convert(source, target, options="pYq1.4Q"):
    target.parent.mkdir(parents=True, exist_ok=True)
    surface = load(source)
    points, cells = tetrahedralize(surface, options)
    actual = boundary(cells)
    expected = np.unique(np.sort(surface.faces, axis=1), axis=0)
    if not np.array_equal(points[:len(surface.vertices)], surface.vertices) or not np.array_equal(actual, expected):
        raise ValueError("Boundary facets or coordinates changed")
    determinant = np.linalg.det(points[cells[:, 1:]] - points[cells[:, :1]])
    volume = determinant.sum() / 6
    if determinant.min() <= 0 or not np.isclose(volume, surface.volume, rtol=1e-7):
        raise ValueError("Invalid tetrahedron orientation or volume")
    meshio.write_points_cells(target, points, [("tetra", cells)], file_format="gmsh22", binary=False)
    write_json(target.with_suffix(".json"), dict(input_sha256=hash_file(source)[0], options=options,
               tetrahedra=len(cells), volume=volume, boundary_faces=len(actual), sha256=hash_file(target)[0]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--options", choices=["pYq1.4Q","pYQ"], default="pYq1.4Q")
    args = parser.parse_args()
    convert(args.source, args.output, args.options)
