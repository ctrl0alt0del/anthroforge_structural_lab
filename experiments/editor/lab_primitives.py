"""Bind editor Phase 5 actions to the same fitter and validated experiment models."""
import gzip
import json
import sys
from functools import lru_cache
import numpy as np
from lab_data import ROOT, study, triangles
from lab_feature import criteria, changed
from lab_sheet import check_resolution
sys.path.insert(0, str(ROOT / "experiments/phase5"))
from assessment import embedding, intact, shape_errors
from parameters import edited, geometry, handles
from phase0 import mesh
from study5 import OUT, run


@lru_cache(maxsize=4)
def published(name):
    record = json.loads(gzip.decompress((OUT / (name+".json.gz")).read_bytes()))
    info = study(name)[0]
    if record["reference"] != info["surface_sha256"] or record["extraction"] != info["medial_sha256"]:
        raise ValueError("The primitive study and the active source differ.")
    return record


def inputs(data):
    name, mode = data["case"], data["fitInput"]
    if mode == "benchmark":
        return published(name), None
    if mode != "active" or study(name)[0]["extractor"] != "mattopo":
        raise ValueError("Choose the published fit or an active MATTopo sheet.")
    level = check_resolution(data["tolerance"])
    feature = criteria(name, data["feature"]) if data.get("feature") else None
    return (published(name) if level == .05 and feature is None else run(name, level, feature)), feature


def catalogue(data):
    record, _ = inputs(data)
    rows = [{**r, "candidates":[{k:v for k,v in a.items() if k!="primitive"} for a in r["candidates"]]} for r in record["regions"]]
    seams = [{k:v for k,v in seam.items() if k!="source_edges"} for seam in record["interfaces"]]
    return dict(specimen=record["specimen"],sheet=record["sheet"],tolerance=record["tolerance"],regions=rows,interfaces=seams)


def at(items, index):
    if type(index) != int or not 0 <= index < len(items):
        raise ValueError("Select an available region or primitive.")
    return items[index]


def adjusted(p, edits, diag):
    if not isinstance(edits,dict) or len(edits) > len(handles(p)[1]):
        raise ValueError("Invalid primitive handle edits.")
    for key in sorted(edits, key=int):
        values = edits[key]
        if str(int(key)) != key or type(values) != list or len(values) not in (2,3):
            raise ValueError("Invalid primitive handle adjustment.")
        p = edited(p, int(key), *values[:2], diag, *values[2:])
    return p


def selection(data):
    record, feature = inputs(data)
    region = at(record["regions"], data["regionIndex"])
    row = at(region["candidates"], data["candidate"])
    if "primitive" not in row:
        raise ValueError(row["error"])
    source = study(data["case"])[1]
    p = adjusted(row["primitive"], data.get("edits",{}), float(np.linalg.norm(source.extents)))
    return record, region, row, p, feature


def exported(data):
    record, region, row, p, feature = selection(data)
    _, source, original, _, _ = study(data["case"])
    body, medial = geometry(p,source,original)
    current = physical_preview(data,row,region,body,medial,feature)
    return dict(schema="anthroforge-lab-primitive/1", specimen=record["specimen"], surface=record["reference"],
                extraction=record["extraction"], sheet=record["sheet"], tolerance=record["tolerance"],
                feature=data.get("feature") if data["fitInput"]=="active" else None, region=region["region"], primitive=p,
                baseline_pass=row["passed"], evaluated=current, baseline_interfaces=record["interfaces"])


def physical_preview(data, row, region, body, medial, feature):
    if not data.get("edits"):
        return dict(checks=row["baseline"], max_error=row["max_error"])
    _, source, _, fields, _ = study(data["case"])
    target = (changed(*feature)[0] if feature else source) if medial is not None else mesh(source.vertices,source.faces[fields["region"]==region["region"]])
    return dict(checks=embedding(body, medial), max_error=shape_errors(target,body,np.linalg.norm(source.extents))["max_error"])


def preview(data):
    _, region, row, p, feature = selection(data)
    _, source, original, _, _ = study(data["case"])
    body, medial = geometry(p, source, original)
    result = physical_preview(data, row, region, body, medial, feature)
    points, roles = handles(p)
    return dict(**result, intact=intact(result["checks"],row["expected_euler"]), solid=triangles(body.vertices,body.faces),
                sheet=triangles(*medial[:2]) if medial is not None else None, handles=points.tolist(), roles=roles)
