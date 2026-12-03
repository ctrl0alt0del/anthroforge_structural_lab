"""Triangulate each chart from shared curve anchors, checking seams and collisions after assembly."""
from collections import defaultdict
import numpy as np
from scipy.spatial import QhullError
from common import incidence, intersection_report, mesh
from rim_disks import disks
from rim_fill import fill
from rim_graph import controls, point_contacts
from rim_constraints import distinct_curves
from rim_audit import betti, paired_arcs


def produce(fields, faces, charts, anchors, locked, tol):
    keep = set(anchors)
    for i in locked:
        keep.update(charts[i][1])
    distinct_curves(charts, keep)
    pieces = []
    for i, chart in enumerate(charts):
        try:
            tri = faces[chart[0]] if i in locked else fill(fields, faces, chart, keep, tol)
        except (QhullError, ValueError, np.linalg.LinAlgError):
            return None, None, {i}
        pieces.append(tri)
    return pieces, keep, set()


def rim_owners(charts, keep):
    owners = defaultdict(list)
    for i, (_, loop) in enumerate(charts):
        controls = [v for v in loop if v in keep]
        for a, b in zip(controls, np.roll(controls, -1)):
            owners[tuple(sorted((a, b)))].append(i)
    return owners


def seam_conflicts(tri, owners, expected):
    edges, index, degree = incidence(tri)
    stars = np.split(np.argsort(index.ravel(), kind="stable") // 3, np.cumsum(degree)[:-1])
    wrong = set()
    for edge, star in zip(edges, stars):
        actual = sorted(owners[star])
        planned = expected.get(tuple(edge))
        if (planned is not None and actual != planned) or (planned is None and (len(actual) != 2 or actual[0] != actual[1])):
            wrong.update(actual)
    for edge in expected.keys() - set(map(tuple, edges)):
        wrong.update(expected[edge])
    return wrong


def conflicts(x, tri, owners, expected):
    wrong = seam_conflicts(tri, owners, expected)
    _, inv, n = np.unique(np.sort(tri, axis=1), axis=0, return_inverse=True, return_counts=True)
    wrong.update(owners[n[inv] > 1])
    flat = np.linalg.norm(np.cross(x[tri[:, 1]] - x[tri[:, 0]], x[tri[:, 2]] - x[tri[:, 0]]), axis=1) <= 1e-15
    wrong.update(owners[flat])
    report = intersection_report(mesh(x, tri))
    if report["pair_count"]:
        wrong.update(owners[np.asarray(report["examples"]).ravel()])
    return wrong


def shared_interior(faces, charts):
    touched = defaultdict(set)
    interior = set()
    for i, (ids, boundary) in enumerate(charts):
        vertices = set(faces[ids].ravel())
        interior.update(vertices - set(boundary))
        for v in vertices:
            touched[v].add(i)
    return {v for v in interior if len(touched[v]) > 1}


def assemble(fields, faces, charts, anchors, locked, tol):
    pieces, keep, wrong = produce(fields, faces, charts, anchors, locked, tol)
    if wrong:
        return None, wrong
    tri = np.vstack(pieces)
    owners = np.repeat(np.arange(len(pieces)), [len(p) for p in pieces])
    xyz = np.vstack((fields[:, :3], fields[faces, :3].mean(axis=1)))
    wrong = conflicts(xyz, tri, owners, rim_owners(charts, keep))
    return (tri, owners, keep), wrong


def restore(model, curve_tol, interior_tol, diagonal):
    v, f, _, _, r = model
    fields = np.column_stack((v, r))
    charts = disks(v, f)
    anchors = controls(v, r, [loop for _, loop in charts], curve_tol) | point_contacts(f) | shared_interior(f, charts)
    return verified_fill(fields, f, charts, anchors, interior_tol, diagonal)


def verified_fill(fields, f, charts, anchors, tol, diagonal):
    locked = set()
    original = betti(fields[:, :3], f, fields[:, 3])
    fallback = False
    while True:
        result, wrong = assemble(fields, f, charts, anchors, locked, tol)
        if not wrong:
            x, tri, r, links, stats = package(fields, f, charts, anchors, locked, result)
            if betti(x, tri, r) == original:
                return x, tri, r, links, dict(**stats, topology_fallback=fallback, paired=paired_arcs(fields[:, :3], charts, result[2], diagonal))
            wrong = set(range(len(charts)))
            fallback = True
        if not wrong - locked:
            raise ValueError("Source charts conflict after exact restoration")
        locked.update(wrong)


def package(fields, faces, charts, anchors, locked, result):
    tri, owners, keep = result
    ids, idx = np.unique(tri, return_inverse=True)
    values = np.vstack((fields, fields[faces].mean(axis=1)))[ids]
    starts = np.cumsum([0] + [len(c[1]) for c in charts])
    lineage = dict(chart_for_face=owners, chart_boundary_offsets=starts, chart_boundaries=np.concatenate([c[1] for c in charts]),
                 shared_controls=np.array(sorted(keep)), simplified_controls=np.array(sorted(anchors)), vertex_references=ids,
                 source_chart_for_face=source_owners(faces, charts), restored_charts=np.array(sorted(locked), int))
    stats = dict(charts=len(charts), restored_charts=len(locked), curve_controls=len(keep), before_validation=len(anchors),
               restored_source_faces=sum(len(charts[i][0]) for i in locked))
    return values[:, :3], idx.reshape(-1, 3), values[:, 3], lineage, stats


def source_owners(faces, charts):
    result = np.zeros(len(faces), int)
    for i, (ids, _) in enumerate(charts):
        result[ids] = i
    return result
