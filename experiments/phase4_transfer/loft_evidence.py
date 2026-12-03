"""Localize loft collisions within and between paths using Phase 4's triangle checker."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import trimesh
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.figure import Figure

from archive import case, write_rows
from guide_transfer import chain_inputs, original_mapping, owners
from cgal_loft.guide import chains
from cgal_loft.sections import cutter
from curves import measure_path
from intersections import intersection_report
from phase0 import to_vtk
from phase1_web.figures import camera
from trunks import forest_paths


def measured_paths(source, fields, graph, policy, work):
    ids = fields["region"]
    rid = np.unique(ids[fields["dimension"]==1]).item()
    nodes,edges,_ = graph
    edges = edges[np.all(owners(source,ids,graph)[edges]==rid,axis=1)]
    paths = chains(edges)[0] if policy=="branches" else forest_paths(nodes,edges)
    cloud = source.vertices[np.unique(source.faces[ids==rid])]
    cut = cutter(to_vtk(source))
    parts = [measure_path(source,ids,rid,nodes[p],cloud,cut,work,str(i)) for i,p in enumerate(paths)]
    if any(len(p[1])!=1 or len(p[2])!=1 for p in parts):
        raise ValueError("Collision attribution requires one continuous loft per path")
    return [p[1][0] for p in parts],[p[2][0] for p in parts]


def diagnostic(parts):
    within = sum(intersection_report(p)["pair_count"] for p in parts)
    joined = trimesh.util.concatenate(parts)
    collisions = intersection_report(joined)
    total = collisions["pair_count"]
    ids = np.array(collisions["examples"],int).ravel()
    return dict(total=total,within=within,between=total-within),joined.triangles[ids]


def sections_panel(axis, surface, pieces, detected, title):
    axes,_,_ = camera(surface,"oblique")
    source = (surface.vertices@axes)[:,:2]
    axis.add_collection(PolyCollection(source[surface.faces],facecolors="#dde4dc",edgecolors="none",antialiased=False))
    for piece in pieces:
        rings = (piece.vertices@axes).reshape(-1,32,3)[:,:,:2]
        axis.add_collection(LineCollection(rings[:,np.r_[np.arange(32),0]],colors="#368277",linewidths=.7))
    if len(detected):
        axis.add_collection(PolyCollection((detected@axes)[:,:,:2],facecolors="#a64321",edgecolors="#a64321",linewidths=.5))
    axis.autoscale()
    axis.set_aspect("equal")
    axis.axis("off")
    axis.set_title(title,fontsize=12,color="#193d37")


def model_for(info, original, lineage, key):
    return next((row,m,d) for row,m,d in chain_inputs(info,original,lineage) if row["method"]==key
                and row["primary"]=="True" and row["arm"] in ("patches","baseline"))


def example(spec, axis, work):
    name,method,policy,title = spec
    info,surface,original,fields,lineage = case(name)
    row,model,destination = model_for(info,original,lineage,method)
    mapping = destination[original_mapping(info,surface,original)]
    base,edited = measured_paths(surface,fields,(model[0],model[2],mapping),policy,work)
    first,hits = diagnostic(base)
    second,_ = diagnostic(edited)
    sections_panel(axis,surface,base,hits,title)
    return [dict(specimen=name,method=method,policy=policy,pose=pose,**data)
            for pose,data in (("baseline",first),("edit",second))]


def build(out):
    cases = [("rib","original","branches","Rib · original branches"),("rib","E07","branches","Rib · E07 branch pruning"),
             ("femur","original","diameter","Femur · original longest path"),("femur","E12","diameter","Femur · E12 longest path")]
    fig = Figure(figsize=(11,4.8),facecolor="#f8f8f2")
    FigureCanvasAgg(fig)
    with TemporaryDirectory(dir=out) as tmp:
        rows = [r for spec,axis in zip(cases,fig.subplots(2,2).flat) for r in example(spec,axis,Path(tmp))]
    fig.text(.5,.015,"Teal = measured contour rings     ·     Rust = example triangles flagged by the crossing test",ha="center")
    fig.subplots_adjust(top=.94,bottom=.07,hspace=.15,wspace=.04)
    fig.savefig(Path(out)/"lofts.png",dpi=145)
    write_rows(out,"loft-collisions.csv",rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    build(args.out)
