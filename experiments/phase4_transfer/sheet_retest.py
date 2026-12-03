"""Replay Phase 4 on the current editor's 0% and 5% patch-guided sheets, plus routed controls."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/editor"))
import model  # Initialize the same research modules as the editor.
from lab_coordinates import domain, routed_graph
from lab_sheet import current
from lab_data import common_frame, study
from archive import write_rows
from assembly import sheet_screen
from atlas_images import camera_settings
from guide_transfer import check_compact, curve_results, original_mapping
from checks import sheet_stability
from inputs import crossed, transformed
from native_charts import direct_charts
from sheet_transfer import physical_result, primary_sheet
from sheets import corner_pairs, facing_faces, sheet_region


def digest(array, dtype):
    return hashlib.sha256(np.ascontiguousarray(array, dtype=dtype).tobytes()).hexdigest()


def model_fields(name, tolerance):
    info, source, original, _, _ = study(name)
    medial, data, record = current(name, tolerance)
    res, _, _, origin, pitch, shape = common_frame(source, {"original": original, "selected": medial})
    quality = record["attempts"][-1]
    return dict(source_sha256=info["surface_sha256"], extraction_sha256=record["routed_sha256"],
                sheet_sha256=hashlib.sha256(data).hexdigest(), guidance=record["guidance"], input=record["input_kind"],
                medial_faces=len(medial[1]), medial_crossings=crossed(*medial[:2]), free_edges=len(medial[2]),
                position_deviation=quality["position"], radius_deviation=quality["radius"],
                grid_diagonal=res, grid_origin=origin.tolist(), grid_pitch=pitch, grid_shape=list(map(int, shape)))


def full_screen(name, rid, surface, ids, out):
    with TemporaryDirectory(dir=out) as folder:
        work = Path(folder)
        first = sheet_region(surface, ids, rid, work, "nominal")
        second = sheet_region(transformed(surface), ids, rid, work, "pose")
        first.update(specimen=name, stability=sheet_stability(work, first, second))
        return sheet_screen(first, work)


def evidence(out, name, tag, surface, candidates, kept):
    source = study(name)[1]
    axes, center, span = camera_settings(source, name)
    colors = np.zeros(len(surface.faces), dtype="u1")
    colors[candidates], colors[kept] = 1, 2
    np.savez_compressed(out / f"{name}-{tag}.npz", vertices=surface.vertices, faces=surface.faces,
                        colors=colors, axes=axes, center=center, span=span)


def wall_screen(name, tag, surface, ids, out):
    rid = primary_sheet(study(name)[3])
    candidates = facing_faces(surface, np.flatnonzero(ids == rid))
    kept, skin, offsets = corner_pairs(surface, ids, candidates)
    score = physical_result(surface, candidates, kept, skin, offsets)
    evidence(out, name, tag, surface, candidates, kept)
    full = None
    if score["status"] == "needs full chart and edit screen":
        checked = full_screen(name, rid, surface, ids, out)
        score["status"] = "passed full screen" if checked["passed"] else "failed full screen"
        full = json.dumps(checked, allow_nan=False)
    return dict(specimen=name, surface=tag, region=rid, vertices_sha256=digest(surface.vertices, "<f8"),
                faces_sha256=digest(surface.faces, "<i8"), region_sha256=digest(ids, "<i8"),
                watertight=bool(surface.is_watertight), full_screen=full, **score)


def sheet_cases(name, out):
    _, source, _, fields, _ = study(name)
    rows = [wall_screen(name, "source", source, fields["region"], out)]
    guides = []
    for tolerance in (0., .05):
        tag = f"restored-{tolerance:.0%}"
        args = (name, "patches", "sheet", tolerance, "sheet", None)
        surface, ids = domain(*args, 2)
        rows.append(dict(**wall_screen(name, tag, surface, ids, out), tolerance=tolerance, **model_fields(name, tolerance)))
        guides.extend(sheet_guides(args, surface, ids, out))
    return rows, guides


def sheet_guides(args, surface, ids, out):
    name, _, _, tolerance, *_ = args
    info, _, _, fields, _ = study(name)
    rows = []
    for rid in np.unique(fields["region"][fields["dimension"] == 1]):
        common = dict(specimen=name, region=int(rid), surface=f"restored-{tolerance:.0%}")
        if not len(current(name, tolerance)[0][2]):
            rows.extend(dict(**common, policy=p, passed=False, reason="no free 1D guide") for p in ("branches","diameter"))
        else:
            graph = routed_graph(*args[:5], surface, args[5])
            rows.extend(curve_rows(common, info, surface, ids, rid, graph, out))
    return rows


def native_evidence(name, out):
    medial = current(name, .05)[0]
    np.savez_compressed(out / (name + "-medial.npz"), vertices=medial[0], faces=medial[1])
    write_rows(out, name + "-uv.csv", direct_charts(name, medial))


def curve_rows(common, info, surface, ids, rid, graph, out):
    scores = curve_results(info, surface, ids, rid, graph, out)
    return [dict(**common, policy=policy, **score) for policy, score in scores.items()]


def controls(name, out):
    info, surface, medial, fields, _ = study(name)
    ids = fields["region"]
    graph = medial[0], medial[2], original_mapping(info, surface, medial)
    rid = np.unique(ids[fields["dimension"] == 1]).item()
    common = dict(specimen=name, region=rid, surface="source", extraction_sha256=info["medial_sha256"])
    rows = curve_rows(common, info, surface, ids, rid, graph, out)
    if np.any(fields["dimension"] == 0):
        rows.append(dict(specimen=name, surface="source", policy="compact", **check_compact(surface, fields, out)))
    return rows


def run(name, out):
    out.mkdir(parents=True, exist_ok=True)
    if study(name)[0]["extractor"] == "mattopo":
        sheets, guides = sheet_cases(name, out)
        write_rows(out, name + "-walls.csv", sheets)
        native_evidence(name, out)
    else:
        with TemporaryDirectory(dir=out) as tmp:
            guides = controls(name, Path(tmp))
    if guides:
        write_rows(out, name + "-controls.csv", guides)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("specimen", choices=["pelvis", "scapula", "rib", "femur"])
    args = parser.parse_args()
    run(args.specimen, args.out)
