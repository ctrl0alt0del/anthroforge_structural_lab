"""Test physical island diameter and curve deviation independently on archived 5% sheets."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from common import BONES, ROOT, case, save
from archive import checked_ma
from atlas_images import camera_settings
from detail_curves import fit_network
from detail_coverage import FootprintBudget
from detail_islands import cleanup, wire_groups
from enclosing_run import angle_footprints, area_checks
from measure import directed_surface
from measurement import structure
from rim_audit import curve_measure
from rim_fair import native_strokes

STORE = ROOT / "benchmarks/phase3-1"
DIAMETERS = (0., .04, .08, .12)
DEVIATIONS = (0., .0075, .015)
SUPPORT = .03
GROUP_DIAMETER = .08


def baseline(name):
    previous = json.loads((STORE / "rim-network.json").read_text())["bones"][name]
    digest = next(row["sha256"] for row in previous["rows"] if row["setting"] == .05)
    with ZipFile(STORE / "rim-network.zip") as archive:
        return checked_ma(archive, name + "/0.05/sheet.ma", digest), digest


def write_json(path, obj):
    path.write_bytes((json.dumps(obj, sort_keys=True, allow_nan=False) + "\n").encode())


def compact(model, face_ids):
    points, faces, _, _, radii = model
    vertices, index = np.unique(faces[face_ids], return_inverse=True)
    return (points[vertices], index.reshape(-1, 3), [], [], radii[vertices]), vertices


def wire_metrics(before, after, controls, diagonal):
    paths = native_strokes(before[0], before[1], diagonal)
    groups = wire_groups(*after[:2])
    unique = {i for record in controls for i in record["controls"]}
    return dict(controls=len(unique), edges=sum(len(s["controls"]) - 1 for s in controls),
                before_turns=sum(curve_measure(before[0][p])[1] for p in paths),
                turns=sum(curve_measure(after[0][p])[1] for p in paths), long_paths=len(paths),
                islands=sum(g["span"] <= GROUP_DIAMETER * diagonal for g in groups),
                group_spans=[g["span"] / diagonal for g in groups], groups=len(groups))


def compare(source, candidate, reference_views, views, diagonal):
    forward = directed_surface(source, candidate, .0025 * diagonal)
    reverse = directed_surface(candidate, source, .0025 * diagonal)
    return dict(position=max(forward[0], reverse[0]) / diagonal, radius=max(forward[1], reverse[1]) / diagonal,
                samples=forward[2] + reverse[2], views=[area_checks(a, b) for a, b in zip(reference_views, views)])


def check_output(path, model, expected):
    checks = structure(path, model, "sheet")
    if checks["abstract_betti"] != expected or checks["crossings"]:
        raise ValueError(f"Invalid sheet {path}: {checks}")
    return dict(**checks, sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def save_candidate(root, before, lineage, deviation, diag, allowed):
    out, curves = fit_network(before, deviation * diag, diag, allowed)
    if np.linalg.norm(out[0] - before[0], axis=1).max() > deviation * diag + 1e-12:
        raise ValueError("Curve fit exceeded requested spatial deviation")
    if np.abs(out[-1] - before[-1]).max() > deviation * diag + 1e-12:
        raise ValueError("Curve fit exceeded requested radius deviation")
    path = root / f"{deviation:g}.ma"
    save(path, out[0], out[1], out[-1])
    write_json(path.with_suffix(".json"), dict(**lineage, curves=curves))
    return path, out, wire_metrics(before, out, curves, diag)


def run_size(folder, baseline_mesh, size, contexts, axes, diagonal, expected, budgets):
    folder.mkdir(parents=True, exist_ok=True)
    faces, history = cleanup(baseline_mesh, size * diagonal, SUPPORT * diagonal, budgets)
    before, ids = compact(baseline_mesh, faces)
    lineage = dict(baseline_vertices=ids.tolist(), baseline_faces=faces.tolist(), removals=history)
    rows = []
    for deviation in DEVIATIONS:
        path, out, wire = save_candidate(folder, before, lineage, deviation, diagonal, budgets[1])
        views = angle_footprints(out, axes)
        errors = {label: compare(src, out, projections, views, diagonal) for label, src, projections in contexts}
        rows.append(dict(size=size, deviation=deviation, removed_pages=len(history), **wire, **errors,
                         **check_output(path, out, expected)))
        print(folder.parent.name, size, deviation, rows[-1]["triangles"], wire["islands"], wire["controls"], flush=True)
    return rows


def run(work, name, guarded):
    _, bone, original, _, _ = case(name)
    source, digest = baseline(name)
    diag = float(np.linalg.norm(bone.extents))
    axes = camera_settings(bone, name)[0]
    sources = [("baseline", source), ("original", original)]
    contexts = [(label, src, angle_footprints(src, axes)) for label, src in sources]
    prior = json.loads((STORE / "rim-network.json").read_text())["bones"][name]["rows"][-1]
    target = work / name
    budgets = [FootprintBudget(contexts[0][2], axes, cap) if guarded else None for cap in (.012, .02)]
    rows = [r for size in DIAMETERS for r in run_size(target / f"{size:g}", source, size, contexts, axes, diag, prior["abstract_betti"], budgets)]
    write_json(target / "scores.json", dict(rows=rows, source_sha256=digest, axes=axes.tolist(),
                                            center=source[0].mean(axis=0).tolist(), diagonal=diag))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("specimen", choices=BONES)
    parser.add_argument("--guarded", action="store_true", help="Limit footprint change relative to the 5% mesh")
    args = parser.parse_args()
    run(args.work, args.specimen, args.guarded)
