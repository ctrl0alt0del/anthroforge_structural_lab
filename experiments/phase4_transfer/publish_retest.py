"""Verify the independent replay against the archived controls and publish the 5% retest."""
import argparse
import hashlib
import json
from pathlib import Path

from publish import check_phase2, table
from archive import ROOT, write_rows
from retest_figures import figure

BONES = ("pelvis", "scapula", "rib", "femur")
FILES = {"walls": BONES[:2], "controls": ("rib", "femur", "pelvis"), "uv": BONES[:2]}
OLD = ROOT / "benchmarks/phase4-transfer"


def replay_rows(first, repeat, kind):
    rows = []
    for name in FILES[kind]:
        filename = f"{name}-{kind}.csv"
        measured = table(first / filename)
        if measured != table(repeat / filename):
            raise ValueError(f"Independent replay differs in {filename}")
        rows.extend(measured)
    return rows


def same_fields(actual, expected, fields):
    if any(actual[k] != expected[k] for k in fields):
        raise ValueError(f"Control differs on {fields} for {actual}")


def check_walls(rows):
    legacy = {r["specimen"]: r for r in table(OLD / "sheets.csv") if r["input"] == "source"}
    for name in BONES[:2]:
        source, full, reduced = [r for r in rows if r["specimen"] == name]
        same_fields(source, legacy[name], ("surface_faces", "candidate_faces", "paired", "facing_coverage", "middle_crossings"))
        same_fields(full, reduced, ("grid_diagonal", "grid_origin", "grid_pitch", "grid_shape", "extraction_sha256"))
        if (full["tolerance"], reduced["tolerance"], full["sheet_sha256"]) != ("0.0", "0.05", full["extraction_sha256"]):
            raise ValueError("Restorations must use the full and reduced versions of the same extraction")


def check_controls(rows):
    old = {(r["specimen"], r["policy"]): r for r in table(OLD / "guides.csv") if r["method"] == "original"}
    compact, = table(OLD / "femur-compact.csv")
    for r in rows:
        if r["policy"] == "compact":
            same_fields(r, compact, tuple(compact))
        elif r["surface"] == "source":
            shared = ("region", "passed", "stations", "coverage", "baseline_crossings", "edited_crossings")
            same_fields(r, old[(r["specimen"], r["policy"])], shared)


def publish_results(first, repeat, out):
    matrices = {k: replay_rows(first, repeat, k) for k in FILES}
    check_walls(matrices["walls"])
    check_controls(matrices["controls"])
    phase2 = check_phase2()
    out.mkdir(parents=True, exist_ok=True)
    for key, rows in matrices.items():
        write_rows(out, key + ".csv", rows)
    for name in BONES[:2]:
        figure(first, name, out / (name + ".png"))
    files = [out / (k + ".csv") for k in FILES] + [out / (n + ".png") for n in BONES[:2]]
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    record = dict(phase2_sha256=phase2, independent_replay="All rows of all three matrices identical", sha256=hashes)
    (out / "verification.json").write_bytes((json.dumps(record, indent=2) + "\n").encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("first", "repeat", "out"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    publish_results(args.first, args.repeat, args.out)
