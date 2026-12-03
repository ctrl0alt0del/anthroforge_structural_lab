"""Run enclosing alternatives and the archived strict comparison. Work directory is disposable."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
import shapely as geo
from shapely.geometry import Polygon
from common import LEVELS, ROOT, case, incidence, load_ma, save
from atlas_images import camera_settings
from enclosing import chart, footprint
from enclosing_collapse import enclosing_collapse
from measure import directed_surface
from measurement import structure
from sheet_cover import junction_floor, retained
from sheet_curves import match_curves


def angle_footprints(model,axes):
    points,faces = model[:2]
    views = [[0,1],[1,2],[2,0]]
    local = points@axes
    return [footprint(local[:,dims],faces,0.) for dims in views]


def area_checks(original,actual):
    lost = original.difference(actual).area/original.area
    added = actual.difference(original).area/original.area
    holes = [Polygon(h) for p in geo.get_parts(original) if p.geom_type=="Polygon" for h in p.interiors]
    resolved = [p for p in holes if p.area>1e-6*original.area]
    occupied = [p.intersection(actual).area/p.area for p in resolved]
    return dict(missing=lost,added=added,openings=len(resolved),largest_filled=occupied[np.argmax([p.area for p in resolved])] if resolved else None)


def measurements(path,src,axes,raw,diag):
    model = load_ma(path)
    metrics = structure(path,model,"sheet")
    distances = [directed_surface(a,b,.0025*diag) for a,b in ((src,model),(model,src))]
    metrics.update(source_distance=distances[0][0]/diag,extra_distance=distances[1][0]/diag,
                   radius=max(d[1] for d in distances)/diag,samples=sum(d[2] for d in distances))
    views = angle_footprints(model,axes)
    metrics["views"] = [area_checks(a,b) for a,b in zip(raw,views)]
    matched = match_curves(src,model,.0025*diag)
    metrics.update(junction_edges=int((incidence(model[1])[-1]>2).sum()),free_edges=len(model[2]),
                   isolated=len(model[3]),matched_arcs=None if matched is None else matched/diag)
    metrics["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    return metrics


def make_model(root,name,kind,k,model,axes,diag):
    v,f,_,_,r = model
    path = root/f"{kind}-{k}.ma"
    if kind=="Combined":
        with ZipFile(ROOT/"benchmarks/phase3-1/geometry.zip") as archive:
            path.write_bytes(archive.read(f"{name}/Combined-{k}.ma"))
    elif kind=="Enclosing":
        save(path,*chart(v,f,r,axes,diag,LEVELS[k],6*LEVELS[k]))
    elif kind in ("Collapse","Quadric"):
        enclosing_collapse(model,axes,diag*LEVELS[k],path,kind=="Quadric")
    else:
        xyz,faces,rr,ids,owners = retained(v,f,r,axes,diag*LEVELS[k])
        save(path,xyz,faces,rr)
        np.savez_compressed(path.with_suffix(".npz"),source_face_ids=ids,witness_source_face_ids=owners)
    return path


def run(work,name):
    root = work/name
    root.mkdir(parents=True,exist_ok=True)
    info,bone,src,_,_ = case(name)
    axes,_,_ = camera_settings(bone,name)
    diag = np.linalg.norm(bone.extents)
    raw = angle_footprints(src,axes)
    rows = []
    for kind in ("Enclosing","Collapse","Quadric","SourceCover","Combined"):
        for k,tol in enumerate(LEVELS):
            path = make_model(root,name,kind,k,src,axes,diag)
            row = dict(kind=kind,level=tol,file=path.name,**measurements(path,src,axes,raw,diag))
            rows.append(row)
            print(name,kind,tol,row["triangles"],row["source_distance"],row["views"][0],flush=True)
    summarize(root,src,info,rows)


def summarize(root,src,info,rows):
    summary = dict(source_sha256=info["medial_sha256"],original_faces=len(src[1]),**junction_floor(src[1]),rows=rows)
    (root/"metrics.json").write_text(json.dumps(summary,allow_nan=False,indent=2)+"\n")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    parser.add_argument("name",choices=("scapula","pelvis"))
    args = parser.parse_args()
    run(args.work,args.name)
