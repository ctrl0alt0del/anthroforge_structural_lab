"""Fit and measure CGAL-guided section lofts on the registered Phase 1 inputs."""
import argparse
from itertools import product
import json
import time
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import numpy as np
from cgal_loft.benchmark import diagnostics, measurement
from cgal_loft.loft import fit, solids
from cgal_loft.sections import cutter
from inventory import hash_file
from phase0 import load, to_vtk, write_json
from phase1_cgal_results import assignment

OUTPUT = Path("benchmarks/cgal-loft")
CASES = ("curved_tube", "ring", "branch", "bent_plate", "rib", "femur", "pelvis", "scapula")


def inputs(case):
    source = Path("benchmarks/phase0-v2/meshes") / case / "baseline.obj"
    root = Path("runs/phase1-official/cgal") / case
    archive = Path("benchmarks/phase1-comparison/archives") / f"cgal-{case}.zip"
    names = ("centres.xyz", "edges.txt", "source.map")
    with ZipFile(archive) as stored:
        for name in names:
            raw = stored.read((root/name).as_posix())
            if not (root/name).exists():
                root.mkdir(parents=True, exist_ok=True)
                (root/name).write_bytes(raw)
            if (root/name).read_bytes() != raw:
                raise ValueError(f"Archived and local guide differ in {case}/{name}")
    return source, root, {p.name: hash_file(p)[0] for p in [source, *(root/n for n in names)]}


def run_case(case, output):
    source, folder, hashes = inputs(case)
    surface = load(source)
    nodes = np.loadtxt(folder/"centres.xyz", ndmin=2)
    edges = np.loadtxt(folder/"edges.txt", dtype=int, ndmin=2)
    mapping = assignment(folder/"source.map", len(surface.vertices), len(nodes))
    pipeline = cutter(to_vtk(surface))
    destination = output/case
    destination.mkdir(parents=True, exist_ok=True)
    results = []
    with ZipFile(destination/"profiles.zip", "w", ZIP_DEFLATED) as archive:
        for density, count in product((8, 24), (12, 32)):
            model = fit(pipeline, surface.vertices, nodes, edges, mapping, density, count)
            results.append(evaluate(case, surface, model, archive))
    write_json(destination/"results.json", dict(specimen=case, inputs_sha256=hashes, variants=results))


def evaluate(case, surface, model, archive):
    key = f"{model['intervals_per_diagonal']}x{model['points_per_profile']}"
    archive.writestr(ZipInfo(key+".json"), json.dumps(model, separators=(",", ":"), allow_nan=False), ZIP_DEFLATED)
    parts = solids(model)
    checks = diagnostics(model, parts)
    metrics = [measurement(surface, parts, resolution) for resolution in (144, 216)]
    print(case, key, checks["rings"], round(metrics[-1]["iou"], 3), flush=True)
    return dict(configuration=key, **checks, measurements=metrics)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", nargs="*", help="Specimen IDs, defaults to all eight")
    parser.add_argument("--output", type=Path, default=Path("runs/cgal-loft-v1"))
    args = parser.parse_args()
    for case in args.cases or CASES:
        started = time.perf_counter()
        run_case(case, args.output)
        print(case, "completed in", round(time.perf_counter()-started, 1), "seconds", flush=True)
