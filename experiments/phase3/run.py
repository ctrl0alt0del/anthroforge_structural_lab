"""Run Phase 3 on archived Phase 1 structures and original Phase 0 surfaces."""
import argparse
import csv
import hashlib
import json
import platform
import time
from importlib.metadata import version
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from classification import SPEC, classify, connectivity, face_colors, surface_graph
from metrics import gate, regional_summary, transition_change, zone_results
from phase0 import load
from render import load_ma

DATA = Path("benchmarks/phase0-v2/meshes")
ARCHIVE = Path("runs/phase2-final")
CASES = ("bent_plate","branch","curved_tube","ring","rib","femur","pelvis","scapula","sphere","bulb_sweep")
METHODS = ("E14","E15","E16","E17","E18","E19")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def input_paths(name, controls):
    if name in ("sphere", "bulb_sweep"):
        return controls / f"{name}.obj", controls / f"{name}.ma"
    surface = DATA / name / "baseline.obj"
    folder = ARCHIVE / f"{name}-mattopo-baseline"
    expected = json.loads((folder / "record.json").read_text())["original"]["sha256"]
    if digest(folder / "original.ma") != expected or digest(surface) != json.loads(surface.with_suffix(".json").read_text())["sha256"]:
        raise ValueError(f"Input hash mismatch for {name}")
    return surface, folder / "original.ma"


def read_segments(path, faces):
    data = np.loadtxt(path, ndmin=2)
    keys = np.sort(data[:, :3].astype(int), axis=1)
    wanted = np.sort(faces, axis=1)
    a, b = np.lexsort(keys.T), np.lexsort(wanted.T)
    if not np.array_equal(keys[a], wanted[b]) or not np.isfinite(data).all():
        raise ValueError(f"SDF/source face mismatch in {path}")
    values = np.empty_like(data[:, 3:])
    values[b] = data[a, 3:]
    return values[:, 0], values[:, 1].astype(int)


def cgal_comparison(name, surface):
    folder = ARCHIVE / f"{name}-cgal-baseline"
    if not folder.exists():
        return {}
    path = folder / "original.ma"
    record = json.loads((folder / "record.json").read_text())
    if digest(path) != record["original"]["sha256"]:
        raise ValueError(f"CGAL input hash mismatch for {name}")
    model = load_ma(path)
    owner = cKDTree(model[0]).query(surface.triangles_center)[1]
    label = connectivity(model).argmax(axis=1)[owner]
    area = np.bincount(label, weights=surface.area_faces, minlength=3) / surface.area
    return {"cgal_ma_sha256":digest(path), "cgal_connectivity_area":area.tolist()}


def measure(name, surface, both, diameters):
    metrics, checks = [], []
    for method in METHODS:
        original, shifted = [item[0][method] for item in both]
        row = regional_summary(surface, original, diameters)
        row["agreement"] = np.average(original == shifted, weights=surface.area_faces)
        row["transition_p95"] = transition_change(surface, original, shifted)
        zones = zone_results(name, surface, original)
        flags = gate(row, zones)
        metrics.append(dict(specimen=name, method=method, **row, **flags, passed=all(flags.values())))
        checks.extend(dict(specimen=name, method=method, **z) for z in zones)
    return metrics, checks


def evaluate(surface, model, segments):
    owner = cKDTree(model[0]).query(surface.triangles_center)[1]
    graph = surface_graph(surface)
    groups = [(ids, graph[ids]) for ids in face_colors(graph)]
    grids = [(SPEC["grid"],0), (SPEC["check_grid"], SPEC["grid_shift_pitch"])]
    both = [classify(surface, model, owner, segments, groups, res, shift) for res, shift in grids]
    return owner, both


def save_fields(path, both, owner, segments, sdf):
    primary, second = both
    evidence = dict(primary[0], **{k + "_check":v for k, v in second[0].items()})
    np.savez_compressed(path, **evidence, sdf=sdf, segments=segments, centre_index=owner,
                        scales=primary[1], scales_check=second[1], pca=primary[3], pca_check=second[3])


def case(name, args):
    start = time.perf_counter()
    path, ma = input_paths(name, args.controls)
    surface, model = load(path), load_ma(ma)
    native = args.sdf / f"{name}.txt"
    sdf, segments = read_segments(native, surface.faces)
    owner, both = evaluate(surface, model, segments)
    rows, zones = measure(name, surface, both, 2 * model[-1][owner] / np.linalg.norm(surface.extents))
    result = args.out / (name + ".npz")
    save_fields(result, both, owner, segments, sdf)
    info = dict(specimen=name, surface=str(path), surface_sha256=digest(path), medial=str(ma), medial_sha256=digest(ma),
                sdf_sha256=digest(native), faces=len(owner), centres=len(model[0]), segments=len(set(segments)),
                grids=[r[2] for r in both], seconds=time.perf_counter()-start, **cgal_comparison(name,surface))
    return rows, zones, info


def write_csv(path, rows):
    with path.open("w", encoding="utf8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run_manifest(cases):
    directory = Path(__file__).parent
    sources = ("protocol.json","classification.py","controls.py","metrics.py","run.py","sdf.cpp","run_sdf.sh")
    return dict(cases=cases, python=platform.python_version(), platform=platform.platform(),
                packages={p:version(p) for p in ("numpy","scipy","trimesh","vtk")},
                source_sha256={s:digest(directory / s) for s in sources})


def run(args):
    args.out.mkdir(parents=True, exist_ok=False)
    rows, zones, cases = [], [], []
    for name in CASES:
        metrics, checks, info = case(name, args)
        rows.extend(metrics)
        zones.extend(checks)
        cases.append(info)
        print(name, round(info["seconds"], 1), flush=True)
    write_csv(args.out / "metrics.csv", rows)
    write_csv(args.out / "zones.csv", zones)
    manifest = run_manifest(cases)
    (args.out / "manifest.json").write_text(json.dumps(manifest,indent=2), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("sdf", "controls", "out"):
        parser.add_argument(option, type=Path)
    run(parser.parse_args())
