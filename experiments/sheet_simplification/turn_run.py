"""Replay corner fitting on the accepted unrestricted sheets, retaining the 1.5% total fit band."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from common import BONES, case, save
from archive import checked_ma
from atlas_images import camera_settings
from detail_run import STORE, angle_footprints, check_output, compare, write_json
from detail_islands import wire_groups
from turn_audit import stroke_scores, summary
from turn_controls import binding, relax, traced
from turn_fillet import initial, rounded

KEY = "free/0.08/0.015"
STAGES = ("selected", "localized", "relaxed", "rounded")


def inputs(name):
    rows = json.loads((STORE / "detail-cleanup.json").read_text())["bones"][name]["rows"]
    digests = {r["key"]: r["sha256"] for r in rows}
    with ZipFile(STORE / "detail-cleanup.zip") as z:
        accepted = checked_ma(z, name + "/" + KEY + ".ma", digests[KEY])
        reference = checked_ma(z, name + "/free/0.08/0.ma", digests["free/0.08/0"])
        lineage = json.loads(z.read(name + "/" + KEY + ".json"))
    if not np.array_equal(accepted[1], reference[1]):
        raise ValueError("Curve and pre-fit meshes have different face correspondence")
    return accepted, reference, lineage, digests[KEY]


def sparse_rows(matrix):
    return [[[int(j), float(row[j])] for j in np.flatnonzero(row)] for row in matrix]


def stages(accepted, reference, records, paths, diagonal):
    base = np.column_stack((accepted[0], accepted[-1]))
    before = np.column_stack((reference[0], reference[-1]))
    identity = initial(len(base), accepted[1])
    yield "selected", base, identity, []
    local, local_cuts = rounded(base, before, accepted[1], diagonal)
    yield "localized", base, local, local_cuts
    moved = relax(accepted, reference[0], records, paths, diagonal)
    cage = np.column_stack((moved, accepted[-1]))
    yield "relaxed", cage, identity, []
    state, cuts = rounded(cage, before, accepted[1], diagonal)
    yield "rounded", cage, state, cuts


def bound(actual, reference, diagonal):
    space = np.linalg.norm(actual[:, :3] - reference[:, :3], axis=1).max() / diagonal
    radius = np.abs(actual[:, 3] - reference[:, 3]).max() / diagonal
    if max(space, radius) > .015 + 3e-12:
        raise ValueError("Corner fitting exceeded the 1.5% pre-fit position/radius band")
    return dict(fit_distance=float(space), fit_radius=float(radius))


def export_controls(cage, state, records, cuts, diagonal):
    ends, t = binding(len(cage), records)
    editable = sorted({i for c in records for i in c["controls"]})
    blend = np.eye(len(cage))[ends[:, 0]] * (1-t[:,None]) + np.eye(len(cage))[ends[:, 1]] * t[:,None]
    return dict(cage=cage.tolist(), controls=editable, curves=records, source_map=sparse_rows(state.source),
                mesh_weights=sparse_rows(state.blend @ blend), corner_decisions=cuts, bone_diagonal=diagonal)


def evaluate(root, stage, context, baseline, axes, diagonal, paths):
    label, cage, state, cuts = stage
    ref, records, expected = baseline
    actual = state.blend @ cage
    prefit = state.source @ np.column_stack((ref[0], ref[-1]))
    out = actual[:, :3], state.faces, [], [], actual[:, 3]
    path = root / (label + ".ma")
    save(path, out[0], out[1], out[-1])
    projections = angle_footprints(out, axes)
    geometry = {k: compare(m, out, views, projections, diagonal) for k, m, views in context}
    strokes = stroke_scores(out[0], prefit[:, :3], paths, state.chains, diagonal)
    write_json(root / (label + ".json"), dict(**export_controls(cage, state, records, cuts, diagonal), strokes=strokes))
    return dict(stage=label, **summary(strokes), **bound(actual, prefit, diagonal), fillets=sum("trim" in c for c in cuts), **geometry,
                groups=len(wire_groups(out[0], out[1])), **check_output(path, out, expected))


def run(work, name):
    root = work / name
    root.mkdir(parents=True, exist_ok=True)
    original_info, bone, original, _, _ = case(name)
    accepted, ref, lineage, digest = inputs(name)
    axes = camera_settings(bone, name)[0]
    diagonal = float(np.linalg.norm(bone.extents))
    context = [(k, m, angle_footprints(m, axes)) for k,m in (("original", original), ("input", accepted))]
    expected = json.loads((STORE / "detail-cleanup.json").read_text())["bones"][name]["rows"][0]["abstract_betti"]
    paths = traced(*ref[:2], diagonal)
    results = [evaluate(root, stage, context, (ref, lineage["curves"], expected), axes, diagonal, paths)
               for stage in stages(accepted, ref, lineage["curves"], paths, diagonal)]
    write_json(root / "scores.json", dict(rows=results, source_sha256=digest, original_sha256=original_info["medial_sha256"],
                                          center=accepted[0].mean(axis=0).tolist(), axes=axes.tolist()))
    print(name, [(r["stage"], r["sharp"], r["acute"], r["triangles"], r["fillets"]) for r in results], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("bone", choices=BONES)
    args = parser.parse_args()
    run(args.work, args.bone)
