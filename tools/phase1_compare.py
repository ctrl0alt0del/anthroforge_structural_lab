"""Compare saved medial outputs with each input in its original coordinate frame."""
import argparse
import json
import subprocess
from pathlib import Path
from phase0 import write_json
from phase1_fidelity import evaluate
from inventory import hash_file

METRIC_VERSION = "2-fixed-reference-grid"


def compare(surface, medial, resolutions, homology):
    raw = subprocess.check_output([str(homology.resolve()), str(medial)], text=True)
    return dict(metric_version=METRIC_VERSION, surface=str(surface.as_posix()), medial=str(medial.as_posix()),
                input_sha256=hash_file(surface)[0], medial_sha256=hash_file(medial)[0],
                topology=json.loads(raw),
                measurements=[evaluate(surface, medial, n) for n in resolutions])


def sources(root, specimen=None):
    for medial in sorted(root.glob("*/*/result.ma")):
        name = medial.parent.name
        if specimen and name != specimen:
            continue
        adjacent = medial.with_name("input.obj")
        surface = Path("benchmarks/phase0-v2/meshes") / name / "baseline.obj"
        yield name, medial.parent.parent.name, adjacent if adjacent.exists() else surface, medial


def run(args):
    args.output.mkdir(parents=True, exist_ok=True)
    for name, method, surface, medial in sources(args.root, args.specimen):
        target = args.output / f"{method}-{name}.json"
        if target.exists():
            prior = json.loads(target.read_text())
            if prior["medial_sha256"] != hash_file(medial)[0] or prior["input_sha256"] != hash_file(surface)[0]:
                raise ValueError(f"Inputs changed for {target}")
            complete = prior.get("metric_version") == METRIC_VERSION
            if complete and [row["resolution"] for row in prior["measurements"]] == args.resolutions:
                continue
        row = compare(surface, medial, args.resolutions, args.homology)
        write_json(target, dict(specimen=name, method=method, **row))
        print(target, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--specimen", help="Evaluate one specimen in this run directory")
    parser.add_argument("--homology", type=Path, required=True)
    parser.add_argument("--resolutions", type=int, nargs="+", default=[144, 216])
    run(parser.parse_args())
