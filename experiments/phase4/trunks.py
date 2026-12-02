"""Compare all graph branches with the diameter path of each acyclic graph component."""
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra

from inputs import graph_data, manifest, node_regions, source
from curves import measure_paths
from checks import curve_stability, control_error
from run_phase4 import poses
from cgal_loft.sections import cutter
from phase0 import to_vtk, write_json
from assembly import curve_screen


def tree_diameter(nodes, edges):
    ids, inv = np.unique(edges,return_inverse=True)
    a,b = inv.reshape(-1,2).T
    weights = np.linalg.norm(nodes[ids[a]]-nodes[ids[b]],axis=1)
    matrix = coo_matrix((np.tile(weights,2),(np.r_[a,b],np.r_[b,a])),shape=(len(ids),)*2).tocsr()
    start = int(dijkstra(matrix,indices=0).argmax())
    distance,prev = dijkstra(matrix,indices=start,return_predecessors=True)
    chain = [int(distance.argmax())]
    while chain[-1]!=start:
        chain.append(int(prev[chain[-1]]))
    return ids[chain]


def forest_paths(nodes, edges):
    if not len(edges):
        return []
    a,b = edges.T
    g = coo_matrix((np.ones(2*len(a)),(np.r_[a,b],np.r_[b,a])),shape=(len(nodes),)*2)
    _, ids = connected_components(g,directed=False)
    result = []
    for i in np.unique(ids[a]):
        component = edges[ids[a]==i]
        if len(component)!=len(np.unique(component))-1:
            return []
        result.append(tree_diameter(nodes,component))
    return result


def evaluate(surface,region,rid,graph,paths,out,key):
    nodes,_,mapping = graph
    edges = np.vstack([np.column_stack((p[:-1],p[1:])) for p in paths])
    cloud = surface.vertices[np.unique(surface.faces[region == rid])]
    cut = cutter(to_vtk(surface))
    return measure_paths(surface,region,rid,nodes,paths,cloud,cut,out,key,edges,mapping)


def compare(info, region, rid, pair, owners, out):
    nodes,all_edges,_ = pair[0][1]
    edges = all_edges[np.all(owners[all_edges]==rid,axis=1)]
    paths = forest_paths(nodes,edges)
    if not paths:
        return None
    key = f"tree-{info['specimen']}-r{rid}"
    records = [evaluate(s,region,rid,g,paths,out,key+k) for (s,g),k in zip(pair,("","-pose"))]
    r,other = records
    r.update(specimen=info["specimen"],region=rid,dimension=1,all_edges=len(edges))
    r["stability"] = curve_stability(out,r,other)
    r["screen"] = curve_screen(r)
    r["control"] = control_error(info["specimen"],r,out)
    return r


def case(info,out):
    surface, dims, ids, areas, _ = source(info)
    if not np.any(dims==1):
        return []
    graph = graph_data(info,surface)
    owners = node_regions(surface,ids,graph[2],graph[0])
    pair = poses(surface,graph)
    records = []
    for rid in np.unique(ids[dims==1]):
        result = compare(info,ids,int(rid),pair,owners,out)
        if result is not None:
            records.append(dict(result,area=float(areas[rid])))
    return records


def run(out):
    out.mkdir(parents=True,exist_ok=False)
    records = [r for info in manifest() for r in case(info,out)]
    write_json(out/"results.json",records)


if __name__ == "__main__":
    run(Path(sys.argv[1])/"trunks")
