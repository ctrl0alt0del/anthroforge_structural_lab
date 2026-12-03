"""Positive manifold control for the envelope adapter and observed native Hu process exits."""
import json
import sys
from collections import Counter
from pathlib import Path
import numpy as np
from common import BONES, case, load_ma
from generate import cohen
from hu import seams, load_off
from patches import local_patch, manifold_patches
from measure import errors
from measurement import structure


def open_disk():
    from scipy.spatial import Delaunay
    rings = [np.zeros((1,2))]
    for k in range(1,10):
        angle = np.arange(8*k)*2*np.pi/(8*k)
        rings.append(k*np.column_stack((np.cos(angle),np.sin(angle)))/9)
    xy = np.vstack(rings)
    xyz = np.column_stack((xy,np.zeros(len(xy))))
    return xyz,Delaunay(xy).simplices,np.empty((0,2),int),np.empty(0,int),np.full(len(xy),.1)


def disk_control(root):
    model = open_disk()
    diag = np.linalg.norm(np.ptp(model[0],axis=0))
    path = root/"disk-envelope.ma"
    cohen(model,.01*diag,path)
    output = load_ma(path)
    return dict(input_triangles=len(model[1]),**structure(path,output,"sheet"),**errors(model,output,diag))


def envelope_patch(name,root):
    _,bone,(v,f,_,p,r),_,_ = case(name)
    ids = manifold_patches(f)[0]
    origin, faces = local_patch(v,f[ids],seams(f))
    model = (v[origin],faces,np.empty((0,2),int),p,r[origin])
    diag = np.linalg.norm(bone.extents)
    output = root/"cohen-control.ma"
    cohen(model,.01*diag,output)
    small = load_ma(output)
    metrics = errors(model,small,diag)
    metrics = {k:(v if v is None or np.isfinite(v) else None) for k,v in metrics.items()}
    return dict(input_triangles=len(faces),**structure(output,small,"sheet"),**metrics)


def records(root):
    results = {"disk":disk_control(root)}
    for name in BONES:
        path = root/name
        jobs = json.loads((path/"status.json").read_text())
        native = [r for r in jobs if r["mode"]=="native"]
        failed = [r for r in jobs if r["mode"]=="locked" and r["exit"]!=0]
        results[name] = dict(envelope_patch=envelope_patch(name,path),hu_native=native,hu_failed_patches=failed)
    results["hu_author_control"] = {k:len(load_off(p)[1]) for k,p in
                                    (("original",root/"hu/data/u.off"),("simplified",root/"hu-author-control.off"))}
    (root/"controls.json").write_text(json.dumps(results,indent=2,allow_nan=False))


if __name__=="__main__":
    records(Path(sys.argv[1]))
