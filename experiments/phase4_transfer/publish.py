"""Verify the paired run and publish its matrices and standalone atlas."""
import argparse
import base64
import csv
import hashlib
import json
import shutil
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from archive import BASE, ROOT, npz, settings, write_rows
from retest_report import section

BONES = ("rib","femur","pelvis","scapula")
HERE = Path(__file__).resolve().parent


def table(path):
    with path.open(encoding="utf8",newline="") as stream:
        return list(csv.DictReader(stream))


def signed(row):
    return tuple(row[k] for k in ("arm","method","setting","sha256"))


def verify_keys(name, rows):
    keys = [signed(r) for r in rows if r["arm"]!="baseline"]
    if len(rows)!=57 or len(set(keys))!=56 or set(keys)!={signed(r) for r in settings(name)}:
        raise ValueError(f"Incomplete or changed Phase 3 sweep in {name}")


def guide_rows(name, run, repeat):
    filename = name+"-guides.csv"
    rows = table(run/filename)
    if rows != table(repeat/filename):
        raise ValueError(f"Guide replay differs on {name}")
    for policy in ("branches","diameter"):
        verify_keys(name,[r for r in rows if r["policy"]==policy])
    return [dict(specimen=name,**r) for r in rows]


def measured_keys(row):
    return (row.get("input"),row.get("arm"),row.get("method"),row.get("setting"))


def matching(row, other):
    return all(str(v)==str(other.get(k,"")) for k,v in row.items())


def sheet_rows(name, run, repeat):
    rows = [r for path in sorted(run.glob(name+"-sheet-*.csv")) for r in table(path)]
    verify_keys(name,[r for r in rows if r["input"]=="represented"])
    check = {measured_keys(r):r for r in rows}
    replay = table(repeat/(name+"-sheet-original-E09.csv"))
    if len(replay)!=7 or not all(matching(r,check[measured_keys(r)]) for r in replay):
        raise ValueError(f"Represented original or E09 sheet replay differs on {name}")
    source = next(r for r in rows if r["input"]=="source")
    historic = next(r for r in table(ROOT/"benchmarks/phase4/regions.csv") if r["specimen"]==name and r["dimension"]=="2")
    for key in ("middle_crossings","facing_coverage"):
        if float(source[key])!=float(historic[key]):
            raise ValueError(f"Original {key} regression on {name}")
    return [dict(specimen=name,**r) for r in rows]


def check_phase2():
    current = ROOT/"benchmarks/dimensional-classification/face-labels.zip"
    expected = json.loads((BASE/"manifest.json").read_text())["phase2_sha256"]
    if hashlib.sha256(current.read_bytes()).hexdigest()!=expected:
        raise ValueError("Phase 2 archive differs")
    with ZipFile(current) as a,ZipFile(BASE/"source-fields.zip") as b:
        for name in BONES:
            source, carried = npz(a,name+".npz"), npz(b,name+"/source.npz")
            if any(not np.array_equal(source[k],carried[k]) for k in ("region","segments","dimension","centre_index")):
                raise ValueError(f"Source face handoff changed on {name}")
    return expected


def publish(run, sheets, repeat, out):
    phase2 = check_phase2()
    out.mkdir(parents=True,exist_ok=False)
    write_rows(out,"guides.csv",[r for n in BONES[:3] for r in guide_rows(n,run,repeat)])
    write_rows(out,"sheets.csv",[r for n in BONES[2:] for r in sheet_rows(n,sheets,repeat)])
    if table(run/"femur-compact.csv")!=table(repeat/"femur-compact.csv"):
        raise ValueError("Compact frame replay differs")
    shutil.copyfile(run/"femur-compact.csv",out/"femur-compact.csv")
    for filename in ("lofts.png","loft-collisions.csv"):
        shutil.copyfile(sheets/filename,out/filename)
    files = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir())}
    record = dict(phase2_sha256=phase2,phase3_manifest_sha256=hashlib.sha256((BASE/"manifest.json").read_bytes()).hexdigest(),
                  files=files,repeat="All guide sweeps, compact screen, both original skins against history, and original + all E09 solid sheets.")
    (out/"verification.json").write_bytes((json.dumps(record,indent=2)+"\n").encode())


def web(out, page):
    tables = {k:table(out/(k+".csv")) for k in ("guides","sheets")}
    study = {n:[r for r in tables["guides" if n in BONES[:2] else "sheets"] if r["specimen"]==n] for n in BONES}
    data = json.dumps(study,separators=(",",":"))
    figure = base64.b64encode((out/"lofts.png").read_bytes()).decode()
    template = (HERE/"report.html").read_text(encoding="utf8")
    page.write_bytes(template.replace("/*STUDY*/",data).replace("/*FIGURE*/",figure).replace("<!--SHEET_RETEST-->",section()).encode())


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("guides","sheets","repeat","out","page"):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    publish(args.guides,args.sheets,args.repeat,args.out)
    web(args.out,args.page)
