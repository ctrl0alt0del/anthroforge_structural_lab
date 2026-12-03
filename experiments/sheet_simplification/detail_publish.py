"""Publish the replay-checked meshes, editable curves and atlas for the 5% detail study."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import numpy as np
from common import BONES, ROOT, incidence, load_ma
from detail_run import STORE, baseline, write_json
from detail_islands import wire_groups
from enclosing_publish import write_member
from rim_fair import strokes
from rim_publish import check_artifact
from sheet_report import display, encoded, render_page
from turn_view_data import attach_turns
from bump_publish import attach_bumps

POLICIES = {"bounded": ("qualified", "qualified-repeat"), "free": ("primary", "repeat")}


def edges_of(path):
    return np.column_stack((path[:-1], path[1:]))


def longest(before, faces, kind):
    edges, _, counts = incidence(faces)
    chosen = edges[counts == 1] if kind == "rim" else edges[counts > 2]
    paths = strokes(before, chosen)
    return max(paths, key=lambda p: np.linalg.norm(np.diff(before[p], axis=0), axis=1).sum())


def trace_data(before, mesh, controls):
    output = {}
    for kind in ("rim", "junction"):
        path = longest(before, mesh[1], kind)
        ids = np.intersect1d(path, controls)
        output[kind] = dict(path=path.tolist(), controls=ids.tolist())
    return output


def preview(model, lineage, source):
    records = lineage["curves"]
    controls = np.array(sorted({v for c in records for v in c["controls"]}))
    result = display(model)
    for key, rim in (("rim", True), ("j", False)):
        segments = [edges_of(c["controls"]) for c in records if (c["incidence"] == 1) == rim]
        result[key] = encoded(np.vstack(segments) if segments else [], "<u2")
    before = source[0][lineage["baseline_vertices"]]
    result.update(controls=controls.tolist(), traces=trace_data(before, model, controls))
    return result


def surviving_groups(model, lineage, source, islands):
    edges, _, counts = incidence(model[1])
    native = np.asarray(lineage["baseline_vertices"])[edges[counts != 2]]
    orig, _, degree = incidence(source[1])
    original = orig[degree != 2]
    remain = set(map(tuple, np.sort(native, axis=1)))
    return [sum(tuple(edge) in remain for edge in original[np.isin(original, island["ids"]).all(axis=1)]) for island in islands]


def publish_case(archive, roots, key, row, source, islands):
    identifier = f"{row['size']:g}/{row['deviation']:g}"
    parts = {}
    for suffix in (".ma", ".json"):
        member = Path(identifier + suffix)
        content = check_artifact(roots[0] / member, roots[1] / member)
        write_member(archive, key + "/" + member.as_posix(), content)
        parts[suffix] = content
    if hashlib.sha256(parts[".ma"]).hexdigest() != row["sha256"]:
        raise ValueError("Published mesh differs from the measured mesh")
    model = load_ma(roots[0] / (identifier + ".ma"))
    lineage = json.loads(parts[".json"])
    row["group_edges_left"] = surviving_groups(model, lineage, source, islands)
    return identifier, preview(model, lineage, source)


def publish_bone(work, name, archive):
    source, digest = baseline(name)
    islands = sorted(wire_groups(*source[:2]), key=lambda g: -g["span"])[1:]
    rows, meshes = [], {}
    for policy, folders in POLICIES.items():
        roots = [work / folder / name for folder in folders]
        scores = json.loads(check_artifact(roots[0] / "scores.json", roots[1] / "scores.json"))
        if scores["source_sha256"] != digest:
            raise ValueError("Input hash mismatch")
        for r in scores["rows"]:
            code, geom = publish_case(archive, roots, name + "/" + policy, r, source, islands)
            rows.append(dict(**r, policy=policy, key=policy + "/" + code))
            meshes[policy + "/" + code] = geom
    return dict(**{k: v for k, v in scores.items() if k != "rows"}, rows=rows, islands=islands), meshes


def generate(work, staged):
    records, viewer = {}, {}
    with ZipFile(staged / "detail-cleanup.zip", "w") as archive:
        for name in BONES:
            stats, geometry = publish_bone(work, name, archive)
            records[name] = stats
            viewer[name] = dict(**stats, meshes=geometry)
    write_json(staged / "detail-cleanup.json", dict(bones=records, settings=24, verified_meshes=48))
    render_detail(viewer, staged / "detail-cleanup.html", STORE)


def render_detail(viewer, target, corner_folder, bump_folder=STORE):
    attach_turns(viewer, corner_folder)
    attach_bumps(viewer, bump_folder, corner_folder)
    payload = json.dumps(dict(bones=viewer), allow_nan=False, separators=(",", ":"))
    render_page("detail_report.html", "detail_view.js", payload, target)


def publish(work):
    with TemporaryDirectory(dir=STORE) as directory:
        staged = Path(directory)
        generate(work, staged)
        for suffix in ("zip", "json", "html"):
            artifact = staged / ("detail-cleanup." + suffix)
            target = ROOT / "docs" if suffix == "html" else STORE
            artifact.replace(target / artifact.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    publish(parser.parse_args().work)
