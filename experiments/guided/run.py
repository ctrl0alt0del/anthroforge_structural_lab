"""Run the guarded automatic and marked MATTopo comparison from the lab root."""
import argparse
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for name in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","VTK_SMP_MAX_THREADS"):
    os.environ[name] = "1"

import numpy as np
from guidance import guided_input, simulated_stroke
from guarded import guarded
from inventory import hash_file
from phase0 import load, write_json
from phase2_e07 import read_json
from phase2_gates import paired_base
from render import load_ma

ROOT = Path("runs/phase2-final")
OUT = Path("runs/guided-pilot-v1")
HOMOLOGY = Path("build/Release/aflab_homology.exe")
NAMES = ("bent_plate","branch","curved_tube","femur","pelvis","rib","ring","scapula","plate_control")


def source(name, arm):
    variant = "ridge" if name=="plate_control" else "bump_small"
    folder = paired_base(ROOT,"mattopo",name) if arm=="base" else ROOT/f"{name}-mattopo-{variant}"
    return folder,Path(read_json(folder/"record.json")["reference"])


def simulated(name, surface, path):
    if name=="plate_control":
        return dict(action="keep",vertices=simulated_stroke(surface),origin="raised-surface crest")
    vertex = read_json(path.with_suffix(".json"))["parameters"]["center_vertex"]
    return dict(action="smooth",vertices=[vertex],origin="generator centre")


def validate(name, surface, mark, path):
    expected = "keep" if name=="plate_control" else "smooth"
    vertices = mark["vertices"]
    if mark["action"]!=expected or not isinstance(vertices,list) or not len(vertices):
        raise ValueError("Missing mark or incorrect action")
    if any(type(i)!=int or not 0<=i<len(surface.vertices) for i in vertices):
        raise ValueError("Invalid source-surface vertex ID")
    if (expected=="smooth" and len(vertices)!=1) or (expected=="keep" and len(set(vertices))<2):
        raise ValueError("Expected one click or a multi-vertex stroke")
    if mark.get("source_sha256",hash_file(path)[0]) != hash_file(path)[0]:
        raise ValueError("Surface fingerprint mismatch")


def prepare(name, arm, model, surface, path, human):
    if arm in ("base","auto"):
        return model,set(),{}
    mark = simulated(name,surface,path) if arm=="simulated" else human
    validate(name,surface,mark,path)
    start = time.perf_counter()
    adjusted,anchors,_,info = guided_input(surface,model,mark)
    return adjusted,anchors,dict(mark=mark,preview_seconds=time.perf_counter()-start,**info)


def skip_decision(target, name, arm, human):
    write_json(target/"record.json",dict(name=name,arm=arm,skipped=True,mark=human))
    return name,arm,"operator skipped"


def execute(job):
    name,arm,output,human = job
    folder,path = source(name,arm)
    surface,model = load(path),load_ma(folder/"original.ma")
    target = output/name/arm
    target.mkdir(parents=True,exist_ok=True)
    if human and human["action"]=="skip":
        return skip_decision(target,name,arm,human)
    start = time.perf_counter()
    model,anchors,info = prepare(name,arm,model,surface,path,human)
    with np.load(folder/"scores.npz") as scores:
        result = guarded(model,scores["E13"],anchors,path,target/"result.ma",HOMOLOGY,name in ("ring","pelvis"))
    return save_result(target,name,arm,path,len(model[0]),info,result,start)


def save_result(target, name, arm, path, size, info, result, start):
    row = dict(name=name,arm=arm,source=str(path),source_sha256=hash_file(path)[0],original_vertices=size)
    write_json(target/"record.json",dict(**row,**info,**result,seconds=time.perf_counter()-start))
    return name,arm,result["measurement"]["topology"]["vertices"]


def attempt(job):
    try:
        return execute(job)
    except Exception as exc:
        name,arm,output,_ = job
        target = output/name/arm
        target.mkdir(parents=True,exist_ok=True)
        write_json(target/"record.json",dict(name=name,arm=arm,error=repr(exc)))
        return name,arm,repr(exc)


def jobs(args):
    if args.operator:
        rows = read_json(args.operator)["cases"]
        if len(rows)!=len(NAMES) or {r["name"] for r in rows}!=set(NAMES):
            raise ValueError("Operator session requires a decision on every input")
        for row in rows:
            path = source(row["name"],"auto")[1]
            if row.get("source_sha256")!=hash_file(path)[0] or not np.isfinite(row["active_seconds"]) or row["active_seconds"]<0:
                raise ValueError("Invalid operator source fingerprint or active time")
        return [(r["name"],"operator",args.output,r) for r in rows]
    return [(n,a,args.output,None) for n in args.names for a in ("base","auto","simulated")]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--jobs",type=int,default=3)
    cli.add_argument("--names",nargs="+",choices=NAMES,default=NAMES)
    cli.add_argument("--operator",type=Path)
    cli.add_argument("--output",type=Path,default=OUT)
    args = cli.parse_args()
    with ProcessPoolExecutor(args.jobs) as pool:
        for result in pool.map(attempt,jobs(args)):
            print(*result,flush=True)


if __name__=="__main__":
    main()
