"""Measure Phase 4 sections, edits, and compact frames with the published centre lineage."""
import argparse
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.spatial import cKDTree

from archive import case, original_row, outputs, write_rows
from assembly import compact_screen, curve_screen
from checks import compact, compact_stability, curve_stability
from curves import curve_region
from inputs import graph_data, transformed
from run_phase4 import poses
from sheets import closest_faces
from trunks import compare


def original_mapping(info, surface, model):
    if info["extractor"] != "cgal":
        return cKDTree(model[0]).query(surface.vertices)[1]
    xyz,edges,mapping = graph_data(dict(info,cgal_ma_sha256=info["medial_sha256"]),surface)
    if not np.allclose(xyz,model[0],atol=1e-12,rtol=0) or set(map(tuple,np.sort(edges,axis=1)))!=set(map(tuple,model[2])):
        raise ValueError("Phase 4 graph and Phase 3 original centre IDs differ")
    return mapping


def label_votes(surface, ids, mapping, size):
    count = int(ids.max()+1)
    corners = mapping[surface.faces]
    keys = corners*count+ids[:,None]
    weight = np.broadcast_to(surface.area_faces[:,None]/3,corners.shape)
    totals = np.bincount(keys[corners>=0],weights=weight[corners>=0],minlength=size*count)
    return totals.reshape(size,count)


def owners(surface, ids, graph):
    nodes,edges,mapping = graph
    if not len(edges) or not np.ptp(ids):
        return np.full(len(nodes),ids[0],dtype=int)
    votes = label_votes(surface,ids,mapping,len(nodes))
    labels = votes.argmax(axis=1)
    empty = np.setdiff1d(np.unique(edges),np.flatnonzero(votes.sum(axis=1)))
    if len(empty):
        labels[empty] = ids[closest_faces(surface,nodes[empty])]
    return labels


def scores(r,screen):
    paths = r["paths"]
    counts = {k:sum(p.get(k,0) for p in paths) for k in ("missing","outside","outside_guide","wrong_region_stations")}
    return dict(**screen,**counts,coverage=r["source_coverage"],baseline_crossings=r["solid_crossings"],
                edited_crossings=r["edited_crossings"],edges=r["edges"],
                path_errors=" | ".join(p["error"] for p in paths if "error" in p))


def curve_results(info, source, ids, rid, graph, out):
    labels = owners(source,ids,graph)
    pair = poses(source,graph)
    rows = [curve_region(s,ids,rid,g,labels,out,"all"+str(i)) for i,(s,g) in enumerate(pair)]
    first = rows[0]
    first["stability"] = curve_stability(out,*rows)
    full = scores(first,curve_screen(first))
    trunk = compare(info,ids,rid,pair,labels,out)
    reduced = scores(trunk,trunk["screen"]) if trunk else dict(passed=False,reason="no eligible tree path")
    return dict(branches=full,diameter=reduced)


def chain_inputs(info, model, lineage):
    yield original_row(info),model,np.arange(len(model[0]))
    for row,output in outputs(info["specimen"]):
        key = "_".join(row[k] for k in ("arm","method","setting"))
        yield row,output,lineage[key+"_destination"]


def check_guides(info, surface, fields, source_map, models, out):
    ids = fields["region"]
    rid = np.unique(ids[fields["dimension"]==1]).item()
    cache,results = {},[]
    for row,model,dest in models:
        graph = model[0],model[2],dest[source_map]
        key = row["sha256"], hashlib.sha256(graph[2].tobytes()).digest()
        if key not in cache:
            cache[key] = curve_results(info,surface,ids,rid,graph,out)
        for policy,result in cache[key].items():
            fields_out = {k:row[k] for k in ("arm","method","setting","primary","sha256")}
            results.append(dict(**fields_out,policy=policy,region=rid,**result))
    return results


def check_compact(surface, fields, out):
    rid = np.unique(fields["region"][fields["dimension"]==0]).item()
    ids = np.flatnonzero(fields["region"]==rid)
    records = [compact(s,rid,ids,out,"cap"+str(i)) for i,s in enumerate((surface,transformed(surface)))]
    first = records[0]
    first["stability"] = compact_stability(out,*records)
    return dict(region=rid,**compact_screen(first),center_distance=first["center_distance"],
                edited_crossings=first["edited_crossings"],center_error=first["stability"]["center_error"],
                axis_gaps=first["axis_gaps"])


def run(name, destination):
    info,surface,model,fields,lineage = case(name)
    source_map = original_mapping(info,surface,model)
    Path(destination).mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=destination) as temp:
        out = Path(temp)
        models = chain_inputs(info,model,lineage)
        rows = check_guides(info,surface,fields,source_map,models,out)
        write_rows(destination,name+"-guides.csv",rows)
        if np.any(fields["dimension"]==0):
            write_rows(destination,name+"-compact.csv",[check_compact(surface,fields,out)])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out")
    parser.add_argument("bone",choices=["rib","femur","pelvis"])
    args = parser.parse_args()
    run(args.bone,args.out)
