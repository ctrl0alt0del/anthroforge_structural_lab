"""Screen serialized sheet candidates against the exact archived structural input."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from common import BASE, LEVELS, COMPARISONS, case, checked_ma, load_ma, mesh, save, settings
from measure import errors
from measurement import occupancy, structure
from atlas_images import common_frame, face_view, scene


def control_files(root,name,original):
    path = root/"Original.ma"
    save(path,original[0],original[1],original[-1])
    yield "Original",None,path
    row = next(r for r in settings(name) if (r["method"],r["arm"],r["setting"])==("E11","patches","0.25"))
    with ZipFile(BASE/"geometry.zip") as z:
        checked_ma(z,row["sha256"]+".ma",row["sha256"])
        path = root/"E11.ma"
        path.write_bytes(z.read(row["sha256"]+".ma"))
    yield "E11",None,path


def inputs(root,name,original):
    yield from control_files(root,name,original)
    for method in COMPARISONS:
        for i,level in enumerate(LEVELS):
            yield method,level,root/f"{method}-{i}.ma"


def evaluate(path, original, frame, raw, diag):
    model = load_ma(path)
    score = structure(path,model,"sheet")
    dims = errors(original,model,diag)
    mask = occupancy(model,frame)
    return dict(**score,**dims,free_edges=len(model[2]),isolated=len(model[3]),
                solid_iou=float((mask & raw).sum()/(mask | raw).sum()))


def failures(row,level,original):
    fail = [k for k in ("sheet","radius","rim","junction") if row[k]>level+1e-10]
    if row["matched"] is None or row["matched"]>level+1e-10:
        fail.append("curve correspondence")
    if row["abstract_betti"]!=original["abstract_betti"] or row["free_edges"] or row["isolated"]:
        fail.append("complex topology")
    if row["crossings"]:
        fail.append("crossings")
    return fail


def footprints(bone,name,paths):
    result = {}
    with scene(bone,name) as state:
        state[0].SetSize(1184,800)
        for method,_,path in paths:
            mask = face_view(mesh(*load_ma(path)[:2]),state)>=0
            if method=="Original":
                reference = mask
            result[path] = dict(view_lost=float((reference & ~mask).sum()/reference.sum()),
                                view_added=float((mask & ~reference).sum()/reference.sum()))
    return result


def run(root,name):
    _,bone,original,_,_ = case(name)
    paths = list(inputs(root,name,original))
    frame = common_frame(bone,{p.name:load_ma(p) for _,_,p in paths})
    raw = occupancy(original,frame)
    views = footprints(bone,name,paths)
    rows = []
    for method,t,path in paths:
        score = evaluate(path,original,frame,raw,np.linalg.norm(bone.extents))
        row = dict(specimen=name,method=method,level=t,file=path.name,**score,**views[path])
        row["failures"] = failures(row,t,rows[0]) if t else []
        rows.append(row)
        print(name,method,t,row["triangles"],row["failures"],flush=True)
        (root/"metrics.json").write_text(json.dumps(rows,allow_nan=False))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("name")
    args = parser.parse_args()
    run(args.root/args.name,args.name)
