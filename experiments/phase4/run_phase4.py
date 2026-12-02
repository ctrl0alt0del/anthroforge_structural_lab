"""Run the settled Phase 3 regions through each applicable coordinate experiment."""
import argparse
import platform
from importlib.metadata import version
from pathlib import Path

import numpy as np

from inputs import ROT, SHIFT, graph_data, manifest, node_regions, source, transformed
from curves import curve_region
from sheets import sheet_region
from checks import compact, compact_stability, control_error, curve_stability, reeb, sheet_stability
from phase0 import write_json


def run_region(surface, region, rid, dim, graph, owners, out, key):
    if dim == 0:
        return compact(surface,rid,np.flatnonzero(region == rid),out,key)
    if dim == 1:
        return curve_region(surface,region,rid,graph,owners,out,key)
    return sheet_region(surface,region,rid,out,key)


def poses(surface, graph):
    nodes,edges,mapping = graph
    return [(surface,graph), (transformed(surface),(nodes@ROT.T+SHIFT,edges,mapping))]


def analyze_region(info, rid, first, ids, area, pair, owners, out):
    dim = int(first[np.flatnonzero(ids==rid)[0]])
    name = info["specimen"]
    key = f"{name}-r{rid}"
    trials = [run_region(s,ids,rid,dim,g,owners,out,key+suffix) for (s,g),suffix in zip(pair,("","-pose"))]
    rec, other = trials
    rec.update(specimen=name,region=rid,dimension=dim,area=float(area))
    verify = (compact_stability,curve_stability,sheet_stability)[dim]
    rec["stability"] = verify(out,rec,other)
    rec["control"] = control_error(name,rec,out)
    if dim == 1:
        rec["reeb"] = reeb(pair[0][0],np.flatnonzero(ids==rid))
    return rec


def specimen(info, out):
    surface, first, ids, areas, agreement = source(info)
    graph = graph_data(info,surface)
    owners = node_regions(surface,ids,graph[2],graph[0])
    pair = poses(surface,graph)
    records = [analyze_region(info,i,first,ids,a,pair,owners,out) for i,a in enumerate(areas)]
    np.savez_compressed(out/(info["specimen"]+"-regions.npz"),ids=ids,dimension=first)
    return dict(specimen=info["specimen"],surface_sha256=info["surface_sha256"],grid_mask_agreement=agreement,
                reference_surface=info["surface"],regions=records)


def run(out, selected):
    out.mkdir(parents=True,exist_ok=False)
    cases = [c for c in manifest() if not selected or c["specimen"] in selected]
    if selected and set(selected) != {c["specimen"] for c in cases}:
        raise ValueError("Unknown specimen")
    results = []
    for info in cases:
        print(info["specimen"],flush=True)
        results.append(specimen(info,out))
        write_json(out/"results.json",results)
    versions = {p:version(p) for p in ("numpy","scipy","vtk","trimesh","matplotlib")}
    write_json(out/"versions.json",dict(python=platform.python_version(),packages=versions))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("cases",nargs="*")
    args = parser.parse_args()
    run(args.out,args.cases)
