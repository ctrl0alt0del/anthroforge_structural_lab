"""Run Phase 4's necessary physical sheet gates on original and represented solids."""
import argparse
from itertools import chain

import numpy as np

from archive import BASE, ROOT, case, npz, original_row, outputs, write_rows
from atlas_images import common_frame
from inputs import crossed
from measurement import occupancy
from medial_volume import reference_mask, surface_from_mask
from phase0 import mesh
from sheets import closest_faces, corner_pairs, facing_faces
from zipfile import ZipFile
import json


def physical(surface, ids, rid):
    selected = np.flatnonzero(ids == rid)
    candidates = facing_faces(surface,selected)
    kept,skin,shifts = corner_pairs(surface,ids,candidates)
    return physical_result(surface,candidates,kept,skin,shifts)


def physical_result(surface, candidates, kept, skin, shifts):
    verts,faces = np.unique(surface.faces[kept],return_inverse=True)
    coverage = surface.area_faces[kept].sum()/surface.area_faces[candidates].sum()
    crossing = crossed((skin+shifts)[verts],faces.reshape(-1,3)) if len(verts) else None
    if coverage >= .8 and crossing == 0:
        status = "needs full chart and edit screen"
    else:
        status = "failed physical gate"
    return dict(surface_faces=len(surface.faces),candidate_faces=len(candidates),paired=len(kept),
                facing_coverage=coverage,middle_crossings=crossing,status=status)


def primary_sheet(fields):
    unique = np.unique(fields["region"][fields["dimension"]==2])
    return unique.item()


def solid(model, frame, reference):
    mask = occupancy(model,frame)
    _,basis,_,origin,pitch,_ = frame
    grid_mesh = surface_from_mask(mask,origin,pitch)
    surface = mesh(grid_mesh.vertices@basis.T,grid_mesh.faces)
    if surface.volume < 0:
        surface.invert()
    return surface,(mask & reference).sum()/(mask | reference).sum()


def transferred(surface, source, ids):
    if np.ptp(ids) == 0:
        return np.full(len(surface.faces),ids[0])
    return ids[closest_faces(source,surface.triangles_center)]


def represented(source, ids, rid, frame, reference, row, model):
    surface,iou = solid(model,frame,reference)
    if not np.isclose(iou,float(row["iou"]),atol=1e-12,rtol=0):
        raise ValueError("Represented solid disagrees with frozen Phase 3 IoU")
    labels = transferred(surface,source,ids)
    score = physical(surface,labels,rid)
    if not surface.is_watertight:
        incidence = np.bincount(surface.edges_unique_inverse)
        score.update(boundary_edges=int(sum(incidence==1)),nonmanifold_edges=int(sum(incidence>2)))
    return dict(input="represented",method=row["method"],arm=row["arm"],sha256=row["sha256"],
                iou=iou,**score)


def partitions(name, source):
    if name != "scapula":
        return []
    with ZipFile(BASE/"source-fields.zip") as archive:
        candidate = npz(archive,"scapula/acromion.npz")["neck_union"].astype(int)
    return [dict(input=label,method="partition",arm="patches",source_area=source.area_faces[candidate==rid].sum()/source.area,
                 **physical(source,candidate,rid)) for rid,label in enumerate(("remaining blade","acromion candidate"))]


def original_trial(info):
    raw = original_row(info)
    study = json.loads((BASE/"manifest.json").read_text())["cases"]
    raw["iou"] = study[info["specimen"]]["original"]["grids"][-1]["iou"]
    return raw


def source_work(name):
    info,source,original,fields,_ = case(name)
    rid,ids = primary_sheet(fields),fields["region"]
    base = dict(input="source",method="all",arm="both",sha256=info["surface_sha256"])
    return [dict(**base,**physical(source,ids,rid))]+partitions(name,source)


def sheets(name, methods):
    info,source,original,fields,_ = case(name)
    rid,ids = primary_sheet(fields),fields["region"]
    trials = list(outputs(name))
    frame = common_frame(source,{i:m for i,m in enumerate([original]+[m for _,m in trials])})
    reference = reference_mask(frame[2],*frame[3:])
    rows,cache = [],{}
    for row,model in chain([(original_trial(info),original)],trials):
        if row["method"] not in methods:
            continue
        if row["sha256"] not in cache:
            cache[row["sha256"]] = represented(source,ids,rid,frame,reference,row,model)
        rows.append(dict(cache[row["sha256"]],**{k:row[k] for k in ("method","arm","setting","primary")}))
    return rows


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out")
    parser.add_argument("bone",choices=["pelvis","scapula"])
    parser.add_argument("methods",nargs="+",help="source, original, or Phase 3 method IDs")
    args = parser.parse_args()
    records = source_work(args.bone) if args.methods==["source"] else sheets(args.bone,args.methods)
    write_rows(args.out,args.bone+"-sheet-"+"-".join(args.methods)+".csv",records)
