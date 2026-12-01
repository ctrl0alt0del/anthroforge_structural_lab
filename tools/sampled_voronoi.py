"""Finite interior Voronoi ridges and source-site poles, in the reference surface frame."""
import numpy as np
from scipy.spatial import Voronoi, QhullError


def diagram(sites):
    try:
        return Voronoi(sites), False
    except QhullError:
        return Voronoi(sites, qhull_options="Qbb Qc Qz QJ"), True


def interior(vertices, bounds, distance, eps):
    valid = np.all(vertices >= bounds[0]-eps, axis=1) & np.all(vertices <= bounds[1]+eps, axis=1)
    radius = np.zeros(len(vertices))
    radius[valid] = np.maximum(-distance(vertices[valid]), 0)
    return radius > eps, radius


def order(vertices, ids, normal, scale):
    length = np.linalg.norm(normal)
    if length == 0:
        return None
    normal = normal / length
    centered = vertices[ids] - vertices[ids].mean(axis=0)
    axis = centered[0] - normal*np.dot(centered[0], normal)
    length = np.linalg.norm(axis)
    if length < 1e-14*scale:
        return None
    axis /= length
    angles = np.arctan2(centered @ np.cross(normal, axis), centered @ axis)
    return ids[np.argsort(angles)]


def add_polygon(ids, inside, edges, faces):
    for a, b in zip(ids, np.roll(ids, -1)):
        if a != b and inside[a] and inside[b]:
            edges.add(tuple(sorted((a,b))))
    if inside[ids].all():
        for a, b in zip(ids[1:-1], ids[2:]):
            triangle = tuple(sorted((ids[0], a, b)))
            if len(set(triangle)) == 3:
                faces.add(triangle)


def ridges(vo, sites, inside, scale):
    edges, faces = set(), set()
    counts = dict(unbounded_ridges_omitted=0, partial_ridges=0, degenerate_ridges=0)
    for (a,b), ids in zip(vo.ridge_points, vo.ridge_vertices):
        if min(ids) < 0 or max(a,b) >= len(sites):
            counts["unbounded_ridges_omitted"] += 1
        elif inside[ids].any():
            polygon = order(vo.vertices, np.asarray(ids), sites[b]-sites[a], scale)
            if polygon is None:
                counts["degenerate_ridges"] += 1
            else:
                add_polygon(polygon, inside, edges, faces)
                counts["partial_ridges"] += int(not inside[ids].all())
    return np.array(sorted(edges),int).reshape(-1,2), np.array(sorted(faces),int).reshape(-1,3), counts


def screen(vertices, edges, faces, distance, scale):
    eps = 1e-10*scale
    if len(edges):
        edges = edges[distance(vertices[edges].mean(axis=1)) <= eps]
    if len(faces):
        pts = vertices[faces]
        keep = distance(pts.mean(axis=1)) <= eps
        for i in range(3):
            keep &= distance((pts[:,i]+pts[:,(i+1)%3])/2) <= eps
        area = np.linalg.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]),axis=1)
        faces = faces[keep & (area > 1e-15*scale**2)]
    return edges, faces


def poles(vo, sites, inside, index):
    assignments = np.full(len(sites), -1, dtype=int)
    for i, region in enumerate(vo.point_region[:len(sites)]):
        ids = np.array([k for k in vo.regions[region] if k >= 0 and inside[k]], dtype=int)
        if len(ids):
            farthest = np.argmax(np.linalg.norm(vo.vertices[ids]-sites[i], axis=1))
            assignments[i] = index[ids[farthest]]
    return assignments


def extract(sites, bounds, distance, scale):
    vo, joggled = diagram(sites)
    inside, radii = interior(vo.vertices, bounds, distance, 1e-10*scale)
    edges, faces, stats = ridges(vo, sites, inside, scale)
    edges, faces = screen(vo.vertices, edges, faces, distance, scale)
    index = np.full(len(inside), -1, dtype=int)
    index[inside] = np.arange(inside.sum())
    mapping = poles(vo, sites, inside, index)
    stats.update(joggled=joggled, voronoi_vertices=len(inside))
    return vo.vertices[inside], radii[inside], index[edges], index[faces], mapping, stats
