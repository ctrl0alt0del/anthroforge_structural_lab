"""Acceptance uses the original medial sheet for both directions of every comparison."""
import numpy as np
from common import intersection_report, mesh
from measure import directed_surface
import shapely
from shapely.geometry import Polygon
from enclosing import footprint

SAMPLE_SPACING = .0025


def validate_input(source, diagonal, tolerance):
    if not (np.isfinite(diagonal) and diagonal > 0 and 0 < tolerance < 1):
        raise ValueError("Supply a positive finite diagonal and a relative tolerance between zero and one.")
    if not len(source[1]):
        raise ValueError("Sheet simplification requires at least one triangular face.")
    tri = source[0][source[1]]
    areas = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    if not np.all(np.isfinite(areas) & (areas > 0)):
        raise ValueError("The input sheet contains a degenerate triangle.")
    if intersection_report(mesh(*source[:2]))["pair_count"]:
        raise ValueError("The input sheet contains crossing triangles.")


def projections(model, axes):
    uvw = model[0] @ axes
    return [footprint(uvw[:, dims], model[1], 0.) for dims in ([0, 1], [1, 2], [2, 0])]


def validation(source, result, diagonal, openings):
    spacing = SAMPLE_SPACING * diagonal
    forward = directed_surface(source, result, spacing)
    reverse = directed_surface(result, source, spacing)
    return dict(source_to_result=forward[0] / diagonal, result_to_source=reverse[0] / diagonal,
                position=max(forward[0], reverse[0]) / diagonal, radius=max(forward[1], reverse[1]) / diagonal,
                samples=forward[2] + reverse[2], crossings=intersection_report(mesh(*result[:2]))["pair_count"],
                **opening_check(result, openings))


def qualifies(metrics, tolerance):
    return not (metrics["crossings"] or metrics["openings_blocked"]) and max(metrics["position"], metrics["radius"]) <= tolerance


def witnesses(model, diagonal, tolerance):
    xyz = model[0]
    axes = np.linalg.svd(xyz - xyz.mean(axis=0), full_matrices=False)[2].T
    minimum = tolerance * diagonal / 2
    views = []
    for view in projections(model, axes):
        holes = [Polygon(h) for p in shapely.get_parts(view) if p.geom_type == "Polygon" for h in p.interiors]
        circles = [shapely.maximum_inscribed_circle(h, minimum / 16) for h in holes if h.area >= np.pi * minimum**2]
        views.append([shapely.get_point(circle, 0) for circle in circles if circle.length >= minimum])
    return axes, views


def opening_check(result, references):
    axes, witnesses = references
    count = sum(map(len, witnesses))
    if not count:
        return dict(openings_checked=0, openings_blocked=0)
    views = projections(result, axes)
    blocked = sum(view.covers(p) for view, points in zip(views, witnesses) for p in points)
    return dict(openings_checked=count, openings_blocked=int(blocked))
