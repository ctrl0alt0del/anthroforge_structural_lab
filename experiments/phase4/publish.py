"""Verify an independent replay, tabulate research screens and publish the offline atlas."""
import argparse
import csv
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

import numpy as np
from inputs import BASE, manifest
from assembly import calibrate, screen
from atlas_data import atlas
from figure import figure
from phase0 import write_json


def provenance(first,out):
    root = Path(__file__).resolve().parent
    files = [p for p in root.iterdir() if p.suffix in (".py",".html",".js",".md")]
    source_hashes = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}
    shared = root.parent / "phase3/dimensional_regions.py"
    source_hashes["../phase3/dimensional_regions.py"] = hashlib.sha256(shared.read_bytes()).hexdigest()
    times = [p.stat().st_mtime for p in first.glob("*.npz")]
    artifact = hashlib.sha256((out/"coordinates.zip").read_bytes()).hexdigest()
    write_json(out/"provenance.json",dict(code_sha256=source_hashes,coordinates_sha256=artifact,
               primary_output_interval_seconds=round(max(times)-min(times),2),peak_memory=None,
               parent_phase3_commit="c4b8036e9fec6326d9bc4501a49f4d66f710cc8c",
               coordinate_system="Baseline source units. Phase 0 source.json contains original-to-baseline transform."))


def equivalent(a,b):
    if type(a) is not type(b):
        return False
    if isinstance(a,dict):
        return a.keys()==b.keys() and all(equivalent(v,b[k]) for k,v in a.items())
    if isinstance(a,list):
        return len(a)==len(b) and all(equivalent(x,y) for x,y in zip(a,b))
    return bool(np.isclose(a,b,rtol=1e-7,atol=1e-9)) if isinstance(a,float) else a==b


def match_array(a,b):
    if a.read_bytes()==b.read_bytes():
        return True
    with np.load(a) as one,np.load(b) as two:
        return set(one.files)==set(two.files) and all(one[k].shape==two[k].shape and
                   np.allclose(one[k],two[k],rtol=1e-7,atol=1e-9,equal_nan=True) for k in one)


def replay(first,second,results):
    refs = json.loads((second/"results.json").read_text())
    if len(results)!=len(manifest()) or [r["specimen"] for r in refs]!=[r["specimen"] for r in results]:
        raise ValueError("Incomplete specimen inventory")
    names = {p.name for p in first.glob("*.npz")}
    if names != {p.name for p in second.glob("*.npz")}:
        raise ValueError("Replay archive membership mismatch")
    errors = sorted(k for k in names if not match_array(first/k,second/k))
    return dict(array_files=len(names),different_arrays=errors,metrics_match=equivalent(results,refs),
                phase3_labels_sha256=hashlib.sha256((BASE/"face-labels.zip").read_bytes()).hexdigest())


def archive_nominal(first,out):
    with zipfile.ZipFile(out/"coordinates.zip","w",zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(first.rglob("*.npz")):
            if "-pose-" not in path.name and not path.stem.endswith("-pose"):
                archive.writestr(zipfile.ZipInfo(path.relative_to(first).as_posix()),path.read_bytes(),zipfile.ZIP_DEFLATED)


def trunk_results(first,second):
    paths = [p/"trunks"/"results.json" for p in (first,second)]
    records, other = [json.loads(p.read_text()) for p in paths]
    files = sorted(paths[0].parent.glob("*.npz"))
    equal = {p.name for p in files} == {p.name for p in paths[1].parent.glob("*.npz")}
    verified = equal and all(match_array(p,paths[1].parent/p.name) for p in files) and equivalent(records,other)
    return {(r["specimen"],r["region"]):r for r in records}, bool(verified)


def evaluate(results,first,second,out):
    trunks,matched = trunk_results(first,second)
    for case in results:
        for r in case["regions"]:
            r["screen"] = screen(r,first)
            trunk = trunks.get((case["specimen"],r["region"]))
            if trunk is not None:
                r["trunk"] = trunk
    table(out/"tree-paths.csv",[row(r) for r in trunks.values()])
    return matched


def table(path,rows):
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w",encoding="utf8",newline="") as stream:
        writer = csv.DictWriter(stream,keys,lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def row(r):
    base = dict(specimen=r["specimen"],region=r["region"],dimension=r["dimension"],area=r["area"])
    plain = {k:v for k,v in r["screen"].items() if not isinstance(v,dict)}
    extra = {k:r[k] for k in ("facing_coverage","source_coverage","source_skin_fraction","ambiguous") if k in r}
    if r["dimension"]==1:
        extra.update(baseline_crossings=r["solid_crossings"],edited_crossings=r["edited_crossings"])
    return dict(base,**plain,**extra)


def tables(results,out):
    rows,methods = [],[]
    for case in results:
        for r in case["regions"]:
            rows.append(row(r))
            for name,score in r["screen"].get("methods",{}).items():
                methods.append(dict(specimen=r["specimen"],region=r["region"],method=name,**score))
    table(out/"regions.csv",rows)
    table(out/"sheet-methods.csv",methods)


def publish(first,second,out):
    out.mkdir(parents=True,exist_ok=False)
    results = json.loads((first/"results.json").read_text())
    repeat = replay(first,second,results)
    repeat["tree_paths_match"] = evaluate(results,first,second,out)
    write_json(out/"results.json",results)
    write_json(out/"verification.json",dict(repeat=repeat,known_sheet=calibrate()))
    shutil.copyfile(first/"versions.json",out/"versions.json")
    tables(results,out)
    archive_nominal(first,out)
    figure(results,first,out/"guides.png")
    atlas(results,first,out/"atlas.html")
    provenance(first,out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("first","second","out"):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    publish(args.first,args.second,args.out)
