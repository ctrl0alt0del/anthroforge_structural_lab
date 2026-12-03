"""Identify short 3D excursions that depart from and rejoin a locally supported trend."""
import numpy as np
from detail_curves import arclength
from rim_graph import deviation
from turn_audit import interp


def unit(vector):
    return vector / max(np.linalg.norm(vector), 1e-15)


def aligned_flanks(points, arc, i, j):
    span = min(.03, .5*(arc[j]-arc[i]))
    if min(arc[i], arc[-1]-arc[j]) < .3*span:
        return False
    a, b = interp(points, arc, [arc[i]-span, arc[j]+span])
    trend = unit(points[j]-points[i])
    left, right = unit(points[i]-a), unit(b-points[j])
    return min(left @ trend, right @ trend) >= .45 and left @ right >= .30


def excursion(points, arc, i, j):
    span = np.linalg.norm(points[j]-points[i])
    if not .005 <= span <= .13 or arc[j]-arc[i] < 1.04*span:
        return None
    distances = deviation(points, np.arange(i,j+1))
    peak = int(np.argmax(distances)) + i
    if distances.max() < .0025 or not aligned_flanks(points, arc, i, j):
        return None
    return peak, float(distances.max()), float(arc[j]-arc[i]-span)


def incident_sides(faces):
    sides = {}
    for face in faces:
        for a,b,c in (face, np.roll(face,1), np.roll(face,2)):
            sides.setdefault(tuple(sorted((a,b))), []).append(c)
    return sides


def rim_side(points, path, sides, i, j, peak):
    trend = unit(points[path[j]]-points[path[i]])
    normal = np.zeros(3)
    for a,b in [(path[i-1],path[i]), (path[j],path[j+1])]:
        inside = points[sides[tuple(sorted((a,b)))][0]] - .5*(points[a]+points[b])
        edge = unit(points[b]-points[a])
        normal += unit(inside - edge*(inside @ edge))
    normal = unit(normal-trend*(normal @ trend))
    delta = points[path[peak]]-points[path[i]]
    sign = normal @ unit(delta - trend*(delta @ trend))
    return "inward" if sign > .35 else ("outward" if sign < -.35 else "uncertain")


def candidates(points, kind, path, sides, controls):
    path = np.asarray(path)
    cycle = path[0] == path[-1]
    ids = np.tile(path[:-1],3) if cycle else path
    arc = arclength(points[ids])
    for i in range(len(path)-1 if cycle else 1, 2*(len(path)-1) if cycle else len(path)-2):
        if ids[i] not in controls:
            continue
        stop = min(len(ids)-1, int(np.searchsorted(arc, arc[i]+.18)), i+len(path)-1)
        for j in range(i+2, stop):
            if ids[j] not in controls or len(np.unique(ids[i:j+1])) != j-i+1:
                continue
            match = excursion(points[ids], arc, i, j)
            if match:
                yield describe(points, kind, ids, sides, i, j, match)


def describe(points, kind, path, sides, i, j, match):
    peak, height, excess = match
    side = rim_side(points,path,sides,i,j,peak) if kind == "rim" else "junction"
    return dict(path=path[i:j+1].tolist(), neighborhood=path[i-1:j+2].tolist(), center=int(path[peak]),
                kind=kind, side=side, height=height, excess=excess)


def distinct(events):
    used, shoulders = set(), set()
    for event in sorted(events,key=lambda e: (-e["excess"],-e["height"],e["path"])):
        ids = event["path"]
        if used.intersection(ids) or shoulders.intersection(ids[1:-1]):
            continue
        used.update(ids[1:-1])
        shoulders.update((ids[0],ids[-1]))
        yield event


def detect(points, faces, paths, controls, diagonal):
    coordinates = points / diagonal
    sides = incident_sides(faces)
    events = (e for kind,path,_ in paths for e in candidates(coordinates,kind,path,sides,controls))
    return list(distinct(events))
