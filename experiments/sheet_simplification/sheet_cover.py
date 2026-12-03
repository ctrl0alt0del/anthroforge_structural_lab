"""Reduce redundant 3D faces while preserving projected coverage and a positional and scalar witness."""
from collections import defaultdict, deque
import numpy as np
import shapely as geo
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import minimum_spanning_tree
from scipy.spatial import cKDTree
from trimesh.triangles import closest_point, points_to_barycentric
from common import incidence
from sheet_curves import network, trace


def junction_floor(faces):
    network_all,_ = network(faces)
    graph = {v:{w:n for w,n in edges.items() if n>2} for v,edges in network_all.items()}
    anchors = {v for v,e in graph.items() if len(e)!=2 or len(set(e.values()))!=1}
    used, arc_sizes = set(),[]
    for v in [*sorted(anchors),*sorted(graph)]:
        for w,n in graph[v].items():
            if tuple(sorted((v,w))) not in used:
                trace(v,w,graph,anchors,used)
                arc_sizes.append(n)
    return dict(junction_arcs=len(arc_sizes),face_floor=(sum(arc_sizes)+2)//3)


def witness_rows(i,candidates,tri,rr):
    tested = np.repeat(tri[candidates],3,axis=0)
    points = np.tile(tri[i],(len(candidates),1))
    near = closest_point(tested, points)
    bary = points_to_barycentric(tested,near,method="cross")
    rr_target = (bary*np.repeat(rr[candidates],3,axis=0)).sum(axis=1)
    field = abs(rr_target-np.tile(rr[i],len(candidates))).reshape(-1,3).max(axis=1)
    pos = np.linalg.norm(points-near,axis=1).reshape(-1,3).max(axis=1)
    return np.maximum(pos,field)


def possible_witnesses(points,faces,radii,tolerance):
    tri,rr = points[faces],radii[faces]
    centers = tri.mean(axis=1)
    size = np.linalg.norm(tri-centers[:,None,:],axis=2).max(axis=1)
    tree = cKDTree(centers)
    rows = []
    for i,center in enumerate(centers):
        ids = np.asarray(tree.query_ball_point(center,tolerance+size.max()))
        dist = np.linalg.norm(centers[ids]-center,axis=1)
        ids = ids[dist<=size[ids]+tolerance+1e-12]
        costs = witness_rows(i,ids,tri,rr)
        rows.append(np.union1d(i,ids[costs<=tolerance]))
    return rows


def covering(rows):
    owners = [[] for _ in rows]
    for i,row in enumerate(rows):
        for candidate in row:
            owners[candidate].append(i)
    return [np.asarray(x,int) for x in owners],np.array([len(r) for r in rows])


def covered_projection(i,polygons,tree,kept,slack):
    ids = tree.query(polygons[i],predicate="intersects")
    ids = ids[(ids!=i)&kept[ids]]
    if not len(ids):
        return polygons[i].area <= slack
    support = geo.union_all(polygons[ids])
    return polygons[i].difference(support).area<=slack


def subset(points,faces,rows,axes):
    polygons = geo.polygons((points@axes)[faces,:2])
    area = geo.area(polygons)
    users,counts = covering(rows)
    active = np.ones(len(faces),bool)
    tree = geo.STRtree(polygons)
    slack = geo.union_all(polygons).area*1e-12/len(faces)
    for i in np.argsort(area, kind="stable"):
        if (counts[users[i]]>1).all() and covered_projection(i,polygons,tree,active,slack):
            active[i] = False
            counts[users[i]] -= 1
    return active


def connecting_tree(faces,selected):
    vertices = faces.max()+1
    v = faces.ravel()
    f = np.repeat(np.arange(len(faces))+vertices,3)
    weights = np.repeat(np.where(selected,1.,len(faces)*4.),3)
    graph = coo_matrix((weights,(f,v)),shape=(vertices+len(faces),)*2).tocsr()
    edges = minimum_spanning_tree(graph+graph.T).tocoo()
    neighbors = defaultdict(set)
    for a,b in zip(edges.row,edges.col):
        neighbors[a].add(b)
        neighbors[b].add(a)
    return vertices,neighbors


def reconnect(faces,selected):
    offset,graph = connecting_tree(faces,selected)
    terminals = set(np.flatnonzero(selected)+offset)
    leaves = deque(i for i,e in graph.items() if len(e)==1 and i not in terminals)
    while leaves:
        i = leaves.popleft()
        for v in graph.pop(i,()):
            graph[v].remove(i)
            if len(graph[v])==1 and v not in terminals:
                leaves.append(v)
    result = selected.copy()
    result[[i-offset for i in graph if i>=offset]] = True
    return result


def retained(points,faces,radii,axes,tol):
    rows = possible_witnesses(points,faces,radii,tol)
    selected = subset(points,faces,rows,axes)
    active = reconnect(faces,selected)
    ids = np.flatnonzero(active)
    vertices,tri = np.unique(faces[ids],return_inverse=True)
    matches = np.array([r[active[r]][0] for r in rows])
    return points[vertices],tri.reshape(-1,3),radii[vertices],ids,matches
