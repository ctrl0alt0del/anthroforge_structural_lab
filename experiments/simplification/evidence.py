"""Publish all sweeps, both guidance arms, source boundaries and operative face maps."""
import argparse
import csv
import io
import json
import shutil
from importlib.metadata import version
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import numpy as np

from boundary_inputs import CURRENT, ROOT, ROUTES
from measurement import experiment
from lineage import records as lineage_records
from inventory import hash_file
from phase2_gates import fidelity_gate


def write_csv(path, rows):
    with path.open("w",newline="",encoding="utf8") as stream:
        writer = csv.DictWriter(stream,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def put(archive, name, data):
    archive.writestr(ZipInfo(name),data,ZIP_DEFLATED)


def verify(folder, repeat):
    record = json.loads((folder/"experiment.json").read_text())
    if record != json.loads((repeat/"experiment.json").read_text()):
        raise ValueError(f"Changed replay: {folder.name}")
    for arm,rows in record["arms"].items():
        if len(rows)!=28 or len({(r["method"],r["setting"]) for r in rows})!=28:
            raise ValueError("Incomplete simplification sweep")
        for row in rows:
            if any(hash_file(p/arm/row["file"])[0]!=row["sha256"] for p in (folder,repeat)):
                raise ValueError("Simplified model hash mismatch")
    if (folder/"evaluation.json").read_bytes() != (repeat/"evaluation.json").read_bytes():
        raise ValueError("Independent grid measurements differ")
    verify_maps(folder, repeat)


def verify_maps(folder, repeat):
    for filename in ("centre-groups.npz","scores.npz","probe-loss.npz"):
        with np.load(folder/filename) as a, np.load(repeat/filename) as b:
            if a.files!=b.files or any(not np.array_equal(a[k],b[k]) for k in a.files):
                raise ValueError(f"Replay mismatch: {filename}")
    for arm in ("regions","patches"):
        for method in ("E08","E09","E11","E12","E13"):
            path = Path(arm)/(method+"-moves.npy")
            if not np.array_equal(np.load(folder/path), np.load(repeat/path)):
                raise ValueError(f"Contraction histories differ: {path}")


def gate_fields(grid):
    hole = None if grid["opening"] is None else dict(reference_opening_covered=grid["opening"])
    return dict(iou=grid["iou"],p95=grid["p95"],projected_hole=hole,chord_relative_error_p95=grid["chord"],
                solid_voxel_betti=grid["betti"],reference_voxel_betti=grid["reference_betti"])


def grid_row(name, row, base, grid, diagonal):
    checks = fidelity_gate(name,gate_fields(base),gate_fields(grid),diagonal)
    return dict(specimen=name,arm=row["arm"],method=row["method"],setting=row["setting"],primary=row["primary"],
                sha256=row["sha256"],centres=row["centres"],triangles=row["triangles"],crossings=row["crossings"],
                abstract_betti=json.dumps(row["abstract_betti"]),resolution=grid["resolution"],iou=grid["iou"],
                raw_iou=base["iou"],p95_diagonal=grid["p95"]/diagonal,chord_p95=grid["chord"],opening=grid["opening"],
                solid_betti=json.dumps(grid["betti"]),source_betti=json.dumps(grid["reference_betti"]),
                fidelity_pass=all(checks.values()),failed_tests=" ".join(k for k,v in checks.items() if not v))


def local_losses(name, maps, masks, area):
    rows = []
    for key in maps.files:
        if key=="eligible": continue
        arm, method = key.split("_")
        losses = area*maps[key]
        tested = area*maps["eligible"]
        for label,mask in masks.items():
            raw, lost = tested[mask].sum(),losses[mask].sum()
            rows.append(dict(specimen=name,arm=arm,method=method,selection=label,source_area=area[mask].sum()/area.sum(),
                             eligible_fraction=raw/(3*area[mask].sum()),loss_inside=lost/raw if raw else None,
                             share_of_all_loss=lost/losses.sum() if losses.sum() else None))
    return rows


def source_data(folder, surface, fields):
    adj = surface.face_adjacency
    cuts = np.ptp(fields["segments"][adj],axis=1)!=0
    result = dict(**fields,boundary_edges=surface.face_adjacency_edges[cuts],boundary_faces=adj[cuts])
    with np.load(folder/"centre-groups.npz") as groups:
        result.update({"centre_"+k:groups[k] for k in groups.files})
    stream = io.BytesIO()
    np.savez_compressed(stream,**result)
    return stream.getvalue()


def package_case(folder, geo, aux, known, geo_rows, local):
    surface, record, fields = experiment(folder)
    data = json.loads((folder/"evaluation.json").read_text())
    put(aux,folder.name+"/lineage.npz",lineage_records(folder,surface,data))
    put(aux,folder.name+"/source.npz",source_data(folder,surface,fields))
    put(aux,folder.name+"/probe-loss.npz",(folder/"probe-loss.npz").read_bytes())
    masks = {f"patch-{p}":fields["segments"]==p for p in np.unique(fields["segments"])}
    if folder.name=="scapula":
        with np.load(folder.parent/"acromion.npz") as selected:
            masks.update(acromion=selected["reference"],other=~selected["reference"])
    with np.load(folder/"probe-loss.npz") as maps:
        local.extend(local_losses(folder.name,maps,masks,surface.area_faces))
    diagonal = np.linalg.norm(surface.extents)
    store_sweeps(folder,data,geo,known,geo_rows,diagonal)
    return dict(input=record["input"],original=data["original"],unowned_centres=record["unowned_centres"])


def store_sweeps(folder, data, archive, known, rows, diagonal):
    for row in data["results"]:
        sha = row["sha256"]
        if sha not in known:
            put(archive,sha+".ma",(folder/row["arm"]/row["file"]).read_bytes())
            known.add(sha)
        for base,grid in zip(data["original"]["grids"],row["grids"],strict=True):
            rows.append(grid_row(folder.name,row,base,grid,diagonal))


def study_sources():
    root = Path(__file__).parent
    sources = ["acromion.py","boundary_inputs.py","run_simplification.py","measurement.py","evaluate.py","methods.py","lineage.py","evidence.py"]
    tools = ["phase2_collapse.py","phase2_scores.py","phase2_scale.py","phase2_branches.py","phase1_fidelity.py","medial_volume.py"]
    editor = ["scapula-example.json","selection_control.py","surface_parts.py","model.py"]
    paths = [root/s for s in sources]+[ROOT/"tools"/s for s in tools]+[ROOT/"experiments/editor"/s for s in editor]
    paths.append(ROOT/"experiments/phase2/protocol.json")
    return {p.resolve().relative_to(ROOT).as_posix():hash_file(p)[0] for p in paths}


def metadata(cases, out):
    files = ["geometry.zip","source-fields.zip","sweep.csv","patch-loss.csv","acromion.csv"]
    return dict(cases=cases,phase2_sha256=hash_file(CURRENT/"face-labels.zip")[0],
                source_sha256=study_sources(),
                packages={p:version(p) for p in ("numpy","scipy","trimesh","vtk","numba")},
                files_sha256={f:hash_file(out/f)[0] for f in files},
                replay="All 224 geometry hashes, input groups, five score vectors and contraction histories, both evaluation grids and every operating-point loss map reproduced.")


def publish(run, repeat, out):
    for name in ROUTES:
        verify(run/name,repeat/name)
    out.mkdir(parents=True,exist_ok=False)
    rows, local, cases, known = [], [], {}, set()
    with ZipFile(out/"geometry.zip","w") as geo, ZipFile(out/"source-fields.zip","w") as aux:
        put(aux,"scapula/acromion.npz",(run/"acromion.npz").read_bytes())
        for name in ROUTES:
            cases[name] = package_case(run/name,geo,aux,known,rows,local)
    write_csv(out/"sweep.csv",rows)
    write_csv(out/"patch-loss.csv",local)
    shutil.copyfile(run/"acromion.csv",out/"acromion.csv")
    (out/"manifest.json").write_bytes((json.dumps(metadata(cases,out),indent=2)+"\n").encode())


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("run","repeat","out"): cli.add_argument(arg,type=Path)
    args = cli.parse_args()
    publish(args.run,args.repeat,args.out)
