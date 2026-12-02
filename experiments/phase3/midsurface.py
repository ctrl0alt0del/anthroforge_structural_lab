"""Compare opposing-wall chord midpoints with the archived raw MATTopo sheet faces."""
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import vtk
from scipy.spatial import cKDTree

from classification import SPEC
from metrics import zones
from phase0 import load, mesh, samples, to_vtk, transform
from phase1_extract import signed_distance
from phase2_e07 import archived_source
from render import load_ma


def cast_starts(surface, rng):
    ids = rng.choice(len(surface.faces), 4096, p=surface.area_faces / surface.area)
    uv = rng.random((len(ids), 2))
    uv[uv.sum(axis=1) > 1] = 1 - uv[uv.sum(axis=1) > 1]
    weights = np.column_stack((1 - uv.sum(axis=1), uv))
    return ids, np.einsum("ij,ijk->ik", weights, surface.triangles[ids])


def wall_hits(surface, starts, faces):
    locator = vtk.vtkStaticCellLocator()
    locator.SetDataSet(to_vtk(surface))
    locator.BuildLocator()
    t, sub, face = vtk.reference(0.), vtk.reference(0), vtk.reference(0)
    hit, pc, cell = [0.]*3, [0.]*3, vtk.vtkGenericCell()
    diag = np.linalg.norm(surface.extents)
    for i, (p, f) in enumerate(zip(starts, faces)):
        n = surface.face_normals[f]
        found = locator.IntersectWithLine(p-n*diag*1e-8, p-n*diag*1.01, diag*1e-10, t, hit, pc, sub, face, cell)
        if found and int(face) != f and n @ surface.face_normals[int(face)] <= -.75:
            yield i, (p + hit) / 2


def raw_sheet(name):
    archive, member = archived_source(name, "mattopo-raw", "baseline")
    with zipfile.ZipFile(archive) as package:
        vertices, faces, *_ = load_ma(zipfile.Path(package, member))
    return mesh(vertices, faces)


def plate_comparison(mid, raw, root, rng):
    vertices, faces, *_ = load_ma(root/"synthetic_source/bent_plate.ma")
    matrix = json.loads((root/"meshes/bent_plate/source.json").read_text())["normalization"]
    true = transform(mesh(vertices, faces), np.array(matrix))
    reference = samples(true, 4096, rng)
    sampled = samples(raw, len(mid), rng)
    distance = signed_distance(true)
    return {k:dict(to_generator_p95=float(np.quantile(np.abs(distance(p)),.95)),
                   from_generator_p95=float(np.quantile(cKDTree(p).query(reference)[0],.95)))
            for k,p in (("chord_midpoints",mid),("raw_sheet_samples",sampled))}


def paired_points(surface, rng):
    faces, starts = cast_starts(surface,rng)
    hits = list(wall_hits(surface,starts,faces))
    ids, mid = np.array([i for i,_ in hits]), np.array([p for _,p in hits])
    return faces, ids, mid


def measure(name, out):
    root = Path("benchmarks/phase0-v2")
    surface = load(root / "meshes" / name / "baseline.obj")
    raw, rng = raw_sheet(name), np.random.default_rng(SPEC["seed"])
    faces, ids, mid = paired_points(surface, rng)
    zone, mask, _ = zones(name,surface)[0]
    use = mask[faces[ids]]
    delta = np.abs(signed_distance(raw)(mid))
    np.savez_compressed(out/(name+"-mid.npz"), mid=mid, source_faces=faces[ids], to_raw=delta)
    result = dict(zone=zone, accepted=len(ids), attempted=len(faces), roi_hit=float(use.sum()/mask[faces].sum()),
                  roi_median_to_raw=float(np.median(delta[use])), roi_p95_to_raw=float(np.quantile(delta[use],.95)))
    if name == "bent_plate":
        result.update(plate_comparison(mid,raw,root,rng))
    return result


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=False)
    data = {n:measure(n,out) for n in ("bent_plate","scapula","pelvis")}
    (out/"midsurface.json").write_text(json.dumps(data,indent=2) + "\n", encoding="utf8")
