"""Summarize measured settings and identify within-input complexity/fidelity Pareto fronts."""
import argparse
import csv
from pathlib import Path

from intersections import intersection_report
from phase0 import mesh, write_json
from phase2_e07 import read_json
from phase2_suite import measurement
from render import load_ma


def table(path, rows):
    rows = list(rows)
    keys = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", newline="", encoding="utf8") as out:
        writer = csv.DictWriter(out,fieldnames=keys,lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def observation(case, label, setting, metric, topology):
    opening = metric["projected_hole"]
    return dict(specimen=case[0],extractor=case[1],variant=case[2],experiment=label,setting=setting,
                resolution=metric["resolution"],vertices=topology.get("vertices",metric.get("balls")),
                faces=topology.get("faces"),medial_betti=topology.get("betti_z2"),
                iou=metric["iou"],surface_p95=metric.get("p95"),chord_p95=metric["chord_relative_error_p95"],
                solid_betti=metric["solid_voxel_betti"],reference_betti=metric["reference_voxel_betti"],
                opening=opening and opening["reference_opening_covered"])


def mesh_settings(folder, case):
    yield "original",1,case["original"]
    for row in read_json(folder/"E07.json"):
        yield "E07",row["cutoff"],row
    for label, rows in case["experiments"].items():
        for row in rows:
            yield label,row["retain"],row
    name,method,variant = case["case"]
    if method == "mattopo" and variant == "baseline":
        qmat = folder.parent/("qmat-"+name)/"metrics.json"
        yield "Q-MAT",.5,read_json(qmat)


def rows_for(folder):
    case = read_json(folder/"record.json")
    for label,setting,row in mesh_settings(folder,case):
        for m in row["measurements"]:
            yield observation(case["case"],label,setting,m,row["topology"])
    sat = [("E10",case["E10"])]
    if case["case"][2]=="baseline":
        sat.append(("E10-power",read_json(folder/"E10-power-cells.json")))
    for label,rows in sat:
        for m in rows:
            yield observation(case["case"],label,m["scale"],m,{})


def pareto(rows):
    candidates = [r for r in rows if r["resolution"]==216 and r["variant"]=="baseline" and r["surface_p95"] is not None]
    for r in candidates:
        target = [1,int(r["specimen"] in ("ring","pelvis")),0]
        if r["medial_betti"]!=target or r["solid_betti"]!=r["reference_betti"]:
            continue
        peers = (q for q in candidates if (q["specimen"],q["extractor"])==(r["specimen"],r["extractor"])
                 and q["medial_betti"]==target and q["solid_betti"]==q["reference_betti"])
        if not any(dominates(q,r) for q in peers):
            yield r


def dominates(a, b):
    key = lambda r: (r["vertices"], -r["iou"], r["surface_p95"], r["chord_p95"])
    x,y = key(a),key(b)
    return x!=y and all(v<=w for v,w in zip(x,y))


def embeddings(root):
    for folder in sorted(root.glob("*-mattopo-baseline")):
        name = folder.name.split("-")[0]
        paths = [folder/"original.ma",folder/"E13-50.ma",root/("qmat-"+name)/"result.ma"]
        for label,p in zip(("original","E13","Q-MAT"),paths):
            points,faces,*_ = load_ma(p)
            if len(faces):
                yield dict(specimen=name,experiment=label,**intersection_report(mesh(points,faces)))
            else:
                yield dict(specimen=name,experiment=label,method="no triangular faces")


def compare_qmat(root, homology):
    for path in sorted(root.glob("qmat-*/result.ma")):
        name = path.parent.name.removeprefix("qmat-")
        surface = Path("benchmarks/phase0-v2/meshes")/name/"baseline.obj"
        write_json(path.with_name("metrics.json"),measurement(surface,path,homology))


def generate(root, output):
    output.mkdir(parents=True,exist_ok=True)
    rows = [r for file in sorted(root.glob("*/record.json")) for r in rows_for(file.parent)]
    table(output/"summary.csv",rows)
    table(output/"pareto.csv",pareto(rows))
    table(output/"embedding.csv",embeddings(root))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--measure-qmat",type=Path,metavar="HOMOLOGY_EXECUTABLE")
    args = parser.parse_args()
    if args.measure_qmat:
        compare_qmat(args.run,args.measure_qmat)
    generate(args.run,args.output)
