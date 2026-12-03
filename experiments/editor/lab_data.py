"""Read the accepted structural lab handoffs in original source coordinates."""
import csv
import sys
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile, Path as Member

import numpy as np

from display import encoded
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"phase4_transfer"))
from archive import BASE, ROOT, case, checked_ma, npz, outputs, settings
from atlas_images import camera_settings, common_frame
from measurement import occupancy
from medial_volume import surface_from_mask
from phase0 import mesh
from phase2_e07 import archived_source
from render import load_ma

BONES = ("rib","femur","pelvis","scapula")
study = lru_cache(maxsize=4)(case)


def triangles(vertices, faces):
    return dict(points=encoded(vertices,"<f4"),faces=encoded(faces,"<u4"))


def outward(surface):
    if surface.volume<0:
        surface = surface.copy()
        surface.invert()
    return surface


def medial(model):
    xyz,faces,edges,points,radii = model
    return dict(**triangles(xyz,faces),edges=encoded(edges,"<u4"),sites=encoded(points,"<u4"),
                radii=encoded(radii,"<f4"),centres=len(xyz),triangles=len(faces),links=len(edges))


def initial_labels(name):
    with ZipFile(ROOT/"benchmarks/dimensional-classification/face-labels.zip") as z:
        return npz(z,name+".npz")["E17"]


def metrics(name):
    folder = ROOT/"benchmarks/phase4-transfer"
    rows = []
    for f in ("guides","sheets"):
        with (folder/(f+".csv")).open(newline="",encoding="utf8") as stream:
            rows.extend(r for r in csv.DictReader(stream) if r["specimen"]==name)
    return rows


@lru_cache(maxsize=4)
def source(name):
    info,surface,_,fields,_ = study(name)
    axes,_,_ = camera_settings(surface,name)
    arrays = {k:encoded(fields[k],"<u2") for k in ("region","segments","dimension")}
    region_table = [dict(id=int(i),dim=int(fields["dimension"][fields["region"]==i][0]),
                         area=surface.area_faces[fields["region"]==i].sum()/surface.area) for i in np.unique(fields["region"])]
    return dict(info=info,geometry=triangles(surface.vertices,surface.faces),fields=arrays,regions=region_table,
                initial=encoded(initial_labels(name),"<u2"),edges=encoded(fields["boundary_edges"],"<u4"),
                eye=axes[:,2].tolist(),up=axes[:,1].tolist(),settings=settings(name),checks=metrics(name))


@lru_cache(maxsize=20)
def reduced(name,arm,method,setting):
    row = next((r for r in settings(name) if (r["arm"],r["method"],r["setting"])==(arm,method,setting)),None)
    if row is None:
        raise ValueError("Choose a published setting for this bone and method.")
    with ZipFile(BASE/"geometry.zip") as z:
        model = checked_ma(z,row["sha256"]+".ma",row["sha256"])
    return row,model


@lru_cache(maxsize=8)
def extraction(name,route):
    info,_,original,_,_ = study(name)
    if route in ("routed",info["extractor"]):
        return original
    if route not in ("cgal","mattopo"):
        raise ValueError("Unknown extraction route.")
    path,member = archived_source(name,route,"baseline")
    with ZipFile(path) as z:
        return load_ma(Member(z,member))


@lru_cache(maxsize=4)
def frame(name):
    _,surface,original,_,_ = study(name)
    models = {r["sha256"]:m for r,m in outputs(name)}
    return common_frame(surface,dict(original=original,**models))


@lru_cache(maxsize=8)
def represented(name,arm,method,setting):
    _,model = reduced(name,arm,method,setting)
    grid = frame(name)
    mask = occupancy(model,grid)
    raw = surface_from_mask(mask,grid[3],grid[4])
    return outward(mesh(raw.vertices@grid[1].T,raw.faces))


def export_reduction(name, arm, method, setting):
    row,_ = reduced(name,arm,method,setting)
    with ZipFile(BASE/"geometry.zip") as z:
        return z.read(row["sha256"]+".ma")
