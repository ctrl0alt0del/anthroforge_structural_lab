"""Populate the existing sheet viewer with actual rounded triangles and matched corner locations."""
import json
from zipfile import ZipFile
import numpy as np
from common import checked_ma
from sheet_report import display, encoded
from sheet_curves import network
from rim_graph import point_contacts

FIT = "free/0.08/0.015"


def shape_data(model, recipe, original_traces, old_strokes):
    xyz, faces, _, _, _ = model
    cage = np.asarray(recipe["cage"])[:, :3]
    result = display(model)
    result.update(v=encoded(np.vstack((xyz, cage)), "<f4"), controls=[len(xyz)+i for i in recipe["controls"]])
    traces = {}
    for kind, base in original_traces.items():
        index = next(i for i,s in enumerate(old_strokes) if s["kind"] == kind and s["path"] == base["path"])
        traces[kind] = dict(path=recipe["strokes"][index]["path"], controls=[len(xyz)+i for i in base["controls"]])
    return dict(**result, traces=traces)


def local_angles(stroke, owners):
    result = {}
    for v, degree in zip(stroke["path"][1:-1], stroke["degrees"]):
        node = owners[v]
        result[node] = max(degree, result.get(node, 0.))
    return result


def examples(before, after, reference, owners):
    for base, output in zip(before, after):
        path = np.asarray(base["path"])
        near = local_angles(output, owners)
        legs = np.linalg.norm(np.diff(reference[path], axis=0), axis=1)
        for j, angle in enumerate(base["degrees"], 1):
            v = int(path[j])
            width = min(legs[j-1], legs[j], .04)
            if angle >= 45 and width >= .004:
                yield dict(center=v, neighborhood=path[j-1:j+2].tolist(), kind=base["kind"], width=float(width),
                           before=angle, after=near.get(v, 0.))


def hotspots(old, recipe, fixed):
    owners = [max(row, key=lambda term: term[1])[0] for row in recipe["source_map"]]
    candidates = list(examples(old["strokes"], recipe["strokes"], np.asarray(old["cage"])[:, :3], owners))
    decisions = {c["center"]:c for c in recipe["corner_decisions"]}
    best = max(candidates, key=lambda c: (c["before"]-c["after"])*c["width"])
    still_sharp = [c for c in candidates if c["after"] > 45]
    worst = max(still_sharp or candidates, key=lambda c: c["after"] * c["width"])
    for c in (best, worst):
        branch = decisions.get(c["center"], {})
        c["reason"] = "a shared attachment" if c["center"] in fixed else ", ".join(branch.get("reasons", []))
    return {"improved":best, "remaining":worst}


def attach_bone(bone, name, results, archive):
    original = json.loads(archive.read(name+"/selected.json"))
    base = bone["meshes"][FIT]
    source = next(r["sha256"] for r in bone["rows"] if r["key"] == FIT)
    if source != results["source_sha256"]:
        raise ValueError("Corner study and atlas use different starting meshes")
    faces = checked_ma(archive, name+"/selected.ma", results["rows"][0]["sha256"])[1]
    fixed = network(faces)[1] | point_contacts(faces)
    for row in results["rows"]:
        stage = row["stage"]
        mesh = checked_ma(archive, name+"/"+stage+".ma", row["sha256"])
        recipe = json.loads(archive.read(name+"/"+stage+".json"))
        bone["meshes"]["turn/"+stage] = shape_data(mesh, recipe, base["traces"], original["strokes"])
        row["examples"] = hotspots(original, recipe, fixed)
    bone["turns"] = results["rows"]


def attach_turns(viewer, folder):
    records = json.loads((folder / "turn-fit.json").read_text())["bones"]
    with ZipFile(folder / "turn-fit.zip") as archive:
        for name, bone in viewer.items():
            attach_bone(bone, name, records[name], archive)
