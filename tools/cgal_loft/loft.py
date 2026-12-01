"""Rebuild indexed branch lofts from editable stations and stored correspondence."""
import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy
from phase0 import mesh
from .guide import chains, guide, stations
from .sections import profile


def world(section):
    return np.asarray(section["center"]) + np.asarray(section["uv"]) @ section["axes"]


def shift_between(a, b):
    a, b = a - a.mean(axis=0), b - b.mean(axis=0)
    costs = [np.sum((a - np.roll(b, shift, axis=0))**2) for shift in range(len(b))]
    return int(np.argmin(costs))


def match(group, closed):
    previous = world(group[0])
    for section in group[1:]:
        shift = shift_between(previous, world(section))
        section["uv"] = np.roll(section["uv"], shift, axis=0).tolist()
        previous = world(section)
    seam = shift_between(previous, world(group[0])) if closed else 0
    return dict(closed=closed, seam=seam, sections=group)


def segments(profiles, closed):
    if closed and None in profiles:
        gap = profiles.index(None)
        profiles = profiles[gap+1:] + profiles[:gap+1]
    groups, current = [], []
    for item in [*profiles, None]:
        if item is not None:
            current.append(item)
        else:
            if len(current) >= 2:
                groups.append(match(current, closed and len(current) == len(profiles)))
            current = []
    return groups


def fit(pipeline, surface, nodes, edges, mapping, density, count):
    paths, leaves = chains(edges)
    branches = []
    for ids in paths:
        points = guide(ids, nodes, leaves, surface, mapping)
        closed = ids[0] == ids[-1]
        profiles = [profile(pipeline, p, t, count) for p, t in stations(points, density, closed)]
        groups = segments(profiles, closed)
        branches.append(dict(node_ids=ids, guide=points.tolist(), closed=closed, groups=groups,
                             requested=len(profiles), missing=sum(p is None for p in profiles)))
    return dict(schema=1, intervals_per_diagonal=density, points_per_profile=count, branches=branches)


def cap(points):
    data = vtk.vtkPoints()
    data.SetData(numpy_to_vtk(np.ascontiguousarray(points), deep=True))
    ids, triangles = vtk.vtkIdList(), vtk.vtkCellArray()
    for i in range(len(points)):
        ids.InsertNextId(i)
    if not vtk.vtkContourTriangulator.TriangulatePolygon(ids, data, triangles):
        raise ValueError("Cap triangulation failed")
    return vtk_to_numpy(triangles.GetConnectivityArray()).reshape(-1, 3).copy()


def strip(a, b):
    next_a, next_b = np.roll(a, -1), np.roll(b, -1)
    return np.vstack((np.column_stack((a, next_a, b)), np.column_stack((next_a, next_b, b))))


def build_group(group):
    rings = np.array([world(section) for section in group["sections"]])
    n, k = rings.shape[:2]
    ids = np.arange(n*k).reshape(n, k)
    faces = [strip(a, b) for a, b in zip(ids, ids[1:])]
    if group["closed"]:
        faces.append(strip(ids[-1], np.roll(ids[0], group["seam"])))
    else:
        faces.extend([cap(rings[0])[:, ::-1], cap(rings[-1]) + (n-1)*k])
    return mesh(rings.reshape(-1, 3), np.vstack(faces))


def groups(model):
    return [group for branch in model["branches"] for group in branch["groups"]]


def solids(model):
    return [build_group(group) for group in groups(model)]
