"""Measure whole 3D excursions on the selected fit, earlier rounded sheet and targeted result."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from bump_fit import fit
from bump_paths import detect
from common import BONES, case, checked_ma
from detail_run import STORE, angle_footprints, write_json
from rim_graph import deviation
from turn_controls import traced
from turn_fillet import initial
from turn_run import evaluate, inputs


def rounded_input(name):
    with ZipFile(STORE / "turn-fit.zip") as archive:
        info = json.loads((STORE / "turn-fit.json").read_text())["bones"][name]
        row = next(r for r in info["rows"] if r["stage"] == "rounded")
        model = checked_ma(archive,name+"/rounded.ma",row["sha256"])
        recipe = json.loads(archive.read(name+"/rounded.json"))
    return model[0], recipe["source_map"], row["sha256"]


def rounded_path(path, source_map):
    chain = [path[0]]
    extras = {}
    for index,row in enumerate(source_map):
        if len(row) == 2:
            a,b = sorted(row)
            extras.setdefault((a[0],b[0]),[]).append((b[1],index))
    for a,b in zip(path,path[1:]):
        samples = sorted(extras.get(tuple(sorted((a,b))),[]),reverse=a>b)
        chain.extend(i for _,i in samples)
        chain.append(b)
    return chain


def fixed_height(points, path, shoulders, diagonal):
    group = np.vstack((shoulders[0],points[path],shoulders[1]))
    return float(deviation(group, np.arange(len(group))).max()/diagonal)


def audit(events, source, result, rounded, diagonal):
    points, mapping, _ = rounded
    for event in events:
        ids = event["path"]
        shoulders = source[[ids[0],ids[-1]]]
        event["rounded_path"] = rounded_path(ids,mapping)
        event["rounded"] = fixed_height(points,event["rounded_path"],shoulders,diagonal)
        event["after"] = fixed_height(result,ids,shoulders,diagonal)
        event["residual"] = event["after"] / event["height"]
    return events


def geometry(folder, name, source, ref, curves, result, paths, info):
    _, _, raw, _, _ = case(name)
    d, axes = info["diagonal"], np.asarray(info["axes"])
    context = [(k,m,angle_footprints(m,axes)) for k,m in (("original",raw),("input",source))]
    stage = "bumps",np.column_stack((result,source[-1])),initial(len(result),source[1]),[]
    return evaluate(folder,stage,context,(ref,curves,info["rows"][0]["abstract_betti"]),axes,d,paths)


def fit_and_measure(folder, name, source, ref, curves, info):
    d = info["diagonal"]
    paths = traced(*ref[:2],d)
    controls = {v for c in curves for v in c["controls"]}
    events = detect(*source[:2],paths,controls,d)
    result = fit(source,ref,curves,events,d)
    rounded = rounded_input(name)
    row = geometry(folder,name,source,ref,curves,result,paths,info)
    audit(events,source[0],result,rounded,d)
    rescan = detect(result,source[1],paths,controls,d)
    return dict(rows=[row],rounded_sha256=rounded[2],events=events,rescan=rescan)


def run(folder, name):
    folder.mkdir(parents=True,exist_ok=True)
    source, ref, lineage, digest = inputs(name)
    info = json.loads((STORE/"detail-cleanup.json").read_text())["bones"][name]
    result = fit_and_measure(folder,name,source,ref,lineage["curves"],info)
    write_json(folder/"scores.json",dict(**result,source_sha256=digest))
    print(name,len(result["events"]),"before,",len(result["rescan"]),"on a fresh scan",flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    parser.add_argument("bone",choices=BONES)
    args = parser.parse_args()
    run(args.work/args.bone,args.bone)
