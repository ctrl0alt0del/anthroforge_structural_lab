"""Replay the current simplifier on the two routed bones and two independently archived controls."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from common import BONES, ROOT, case, checked_ma, load_ma
from atlas_images import camera_settings
from detail_run import STORE, write_json
from enclosing_run import angle_footprints, area_checks
from measurement import structure
from phase0 import load
from simplify_sheet import save_result, simplify
from sheet_site_audit import scores
from turn_controls import binding

CASES = (*BONES, "bent_plate", "ring")


def read_source(name):
    if name in BONES:
        info, bone, model, _, _ = case(name)
        return info["medial_sha256"], bone, model
    root = ROOT / "benchmarks/phase1-comparison"
    info = json.loads((root / "official" / f"mattopo-{name}.json").read_text())
    with ZipFile(root / "archives" / f"mattopo-{name}.zip") as archive:
        model = checked_ma(archive, info["medial"], info["medial_sha256"])
    return info["medial_sha256"], load(ROOT / info["surface"]), model


def previous(name):
    row = json.loads((STORE / "bump-fit.json").read_text())["bones"][name]["rows"][0]
    with ZipFile(STORE / "bump-fit.zip") as archive:
        return checked_ma(archive, name + "/bumps.ma", row["sha256"]), row


def check_controls(model, curves):
    field = np.column_stack((model[0], model[-1]))
    ends, t = binding(len(field), curves)
    restored = (1 - t[:, None]) * field[ends[:, 0]] + t[:, None] * field[ends[:, 1]]
    np.testing.assert_allclose(restored, field, atol=2e-13, rtol=1e-12)
    return len({v for curve in curves for v in curve["controls"]})


def audit_output(work, name, raw, result, meta):
    path = work / (name + ".ma")
    save_result(path, result, meta)
    reopened = load_ma(path)
    with_source = work / (name + "-source.ma")
    save_result(with_source, raw, {})
    original = structure(with_source, raw, "sheet")
    reduced = structure(path, reopened, "sheet")
    if original["abstract_betti"] != reduced["abstract_betti"] or reduced["crossings"]:
        raise ValueError(f"Topology or embedding changed for {name}")
    return dict(**reduced, controls=check_controls(reopened, meta["curves"]),
                strokes=len(meta["curves"]), original_faces=len(raw[1]),
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(), retractions=len(meta["patch_retractions"]))


def compare_bone(name, raw, result, bone):
    old, row = previous(name)
    axes = camera_settings(bone, name)[0]
    views = [area_checks(x, y) for x, y in zip(angle_footprints(raw, axes), angle_footprints(result, axes))]
    summary = dict(previous_faces=row["triangles"], previous=row["original"], views=views)
    if name == "pelvis":
        marks = json.loads((STORE / "hip-seam-sites.json").read_text())
        summary["marked_sites"] = scores(old, result, marks, np.linalg.norm(bone.extents))
    return summary


def run(work, name):
    work.mkdir(parents=True, exist_ok=True)
    digest, bone, raw = read_source(name)
    result, meta = simplify(raw, .05, float(np.linalg.norm(bone.extents)))
    meta["source_sha256"] = digest
    summary = audit_output(work, name, raw, result, meta)
    if name in BONES:
        summary.update(compare_bone(name, raw, result, bone))
    write_json(work / (name + "-scores.json"), dict(source_sha256=digest, attempts=meta["attempts"], **summary))
    print(name, summary["triangles"], summary["controls"], meta["attempts"][-1], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("name", choices=CASES)
    args = parser.parse_args()
    run(args.work, args.name)
