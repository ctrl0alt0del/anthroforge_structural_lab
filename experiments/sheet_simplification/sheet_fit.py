"""Fit shared controls to continuous structural strokes and their medial-radius field."""
from collections import Counter
import numpy as np
from common import incidence
from detail_curves import install_chord, minimum_links
from rim_graph import point_contacts
from sheet_strokes import continuous_paths, intervals, record
from sheet_registration import register


def attachments(model):
    _, faces, free, _, _ = model
    edges, _, counts = incidence(faces)
    degrees = Counter(edges[counts != 2].ravel())
    return {v for v, n in degrees.items() if n != 2} | point_contacts(faces) | set(np.asarray(free).ravel())


def fit_span(reference, points, radii, faces, path, scale):
    cuts = minimum_links(reference, points, radii, path, scale)
    parts = []
    for a, b in zip(cuts, cuts[1:]):
        parts.extend(install_chord(reference, points, radii, faces, path[a:b + 1], scale, None))
    return parts


def fit(source, model, scale):
    ref, faces, free, isolated, _ = model
    fixed = attachments(model)
    strokes = continuous_paths(ref, faces)
    paths = [intervals(p, fixed) for p in strokes]
    points, radii = register(source, model, strokes, scale)
    edges, _, counts = incidence(faces)
    degree = dict(zip(map(tuple, edges), map(int, counts)))
    records = []
    for path in paths:
        parts = [item for p in path for item in fit_span(ref, points, radii, faces, p, scale)]
        records.append(record(parts, degree))
    return (points, faces, free, isolated, radii), records
