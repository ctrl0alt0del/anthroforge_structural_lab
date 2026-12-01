"""Run E07 on archived CGAL and MATTopo exports from the repository root."""
import argparse
import json
import platform
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from inventory import hash_file
from phase0 import load, write_json
from phase1_compare import compare, METRIC_VERSION
from phase2_branches import removals, terminal_branches, write_reduced

BENCHMARKS = Path("benchmarks")
PHASE1 = BENCHMARKS/"phase1-comparison"
REPAIRED = BENCHMARKS/"mattopo-power-clip"
FRACTIONS = (0, .01, .03, .05, .10)
RESOLUTIONS = [144, 216]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def archived_source(name, method, variant):
    if variant != "baseline":
        return BENCHMARKS/"phase2-e07/branch-controls.zip", f"runs/phase2-e07-control-inputs/{variant}/result.ma"
    if method == "cgal":
        archive = PHASE1/"archives"/f"cgal-{name}.zip"
        return archive, f"runs/phase1-official/cgal/{name}/result.ma"
    if name in read_json(REPAIRED/"results.json")["verified_runs"]:
        return REPAIRED/f"{name}.zip", f"runs/phase1-clip-verified/{method}/{name}/result.ma"
    return PHASE1/"archives"/f"mattopo-{name}.zip", f"runs/phase1-final/{method}/{name}/result.ma"


def load_case(key, folder):
    name, method, variant = key
    surface = BENCHMARKS/"phase0-v2/meshes"/name/(variant+".obj")
    reference_hash = hash_file(surface)[0]
    if read_json(surface.with_suffix(".json"))["sha256"] != reference_hash:
        raise ValueError(f"Modified reference surface {surface}")
    archive, member = archived_source(*key)
    original = folder/"original.ma"
    with ZipFile(archive) as zf:
        original.write_bytes(zf.read(member))
    provenance = dict(reference=surface.as_posix(), reference_sha256=reference_hash,
                      archive=archive.as_posix(), archive_sha256=hash_file(archive)[0], member=member)
    return surface, original, provenance


def historical_metrics(surface, medial, key):
    name, method, variant = key
    path = PHASE1/"official"/f"{method}-{name}.json"
    if variant != "baseline" or not path.is_file():
        return None
    record = read_json(path)
    if record["input_sha256"] != hash_file(surface)[0] or record["medial_sha256"] != hash_file(medial)[0]:
        return None
    if record["metric_version"] != METRIC_VERSION or [v["resolution"] for v in record["measurements"]] != RESOLUTIONS:
        return None
    return record


def evaluate_geometry(surface, path, key, homology, original):
    record = historical_metrics(surface, path, key) if original else None
    cached = record is not None
    if not cached:
        record = compare(surface, path, RESOLUTIONS, homology)
    return dict(file=path.name, sha256=record["medial_sha256"], topology=record["topology"],
                measurements=record["measurements"], reused_phase1_measurement=cached)


def geometry_for(removed, source, folder, fraction, known):
    selected = tuple(removed)
    if selected not in known:
        path = folder/f"pruned-{int(fraction*100):02d}.ma"
        write_reduced(source, path, removed)
        known[selected] = path
    return known[selected]


def sweep(key, surface, source, branches, homology):
    known, geometry, levels = {(): source}, {}, []
    for fraction in FRACTIONS:
        removed, count = removals(branches, fraction)
        path = geometry_for(removed, source, source.parent, fraction, known)
        if path.name not in geometry:
            geometry[path.name] = evaluate_geometry(surface, path, key, homology, path == source)
        levels.append(dict(fraction=fraction, branches_removed=count, vertices_removed=len(removed), file=path.name))
    return dict(levels=levels, geometry=geometry)


def run_case(key, destination, homology):
    start = time.perf_counter()
    folder = destination/"-".join(key)
    folder.mkdir()
    surface, source, provenance = load_case(key, folder)
    diagonal = float(np.linalg.norm(load(surface).extents))
    branches = terminal_branches(source, diagonal)
    result = sweep(key, surface, source, branches, homology)
    record = dict(specimen=key[0], method=key[1], variant=key[2], input=provenance, reference_diagonal=diagonal,
                  branches=branches, elapsed_seconds=time.perf_counter()-start, **result)
    write_json(folder/"record.json", record)
    print(folder.name, flush=True)


def cases():
    names = sorted(p.name for p in (BENCHMARKS/"phase0-v2/meshes").iterdir() if p.is_dir())
    baselines = [(name, method, "baseline") for name in names for method in ("cgal", "mattopo-raw", "mattopo")]
    return baselines + [("branch", "cgal", size) for size in ("bump_small", "bump_large")]


def run_metadata(args):
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    sources = ["tools/phase2_e07.py", "tools/phase2_branches.py", "tools/cgal_loft/guide.py"]
    return dict(experiment="E07", fractions=FRACTIONS, resolutions=RESOLUTIONS, command=sys.argv,
                host=platform.platform(), python=platform.python_version(), base_revision=revision,
                source_sha256={p: hash_file(Path(p))[0] for p in sources}, jobs=args.jobs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--homology", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    write_json(args.output/"run.json", run_metadata(args))
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(run_case, cases(), repeat(args.output), repeat(args.homology)))


if __name__ == "__main__":
    main()
