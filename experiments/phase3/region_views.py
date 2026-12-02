"""Index the visible connected prediction at each pixel of an atlas view."""
import base64

import numpy as np
from scipy.ndimage import distance_transform_edt, find_objects

from classification import labels
from metrics import regions


def dimension_fields(evidence):
    fields = {k:evidence[k] for k in ("E14","E15","E16","E17","E18","E19","E19_unregularized")}
    for index, key in ((0, "pca4"), (2, "pca16")):
        fields[key] = labels(evidence["pca"][:, index])[evidence["centre_index"]]
    return fields


def region_index(surface, fields):
    maps, records = {}, {}
    for key, field in fields.items():
        ids, area = regions(surface, field)
        _, first = np.unique(ids, return_index=True)
        maps[key] = ids
        records[key] = [dict(dimension=int(field[f]), area=float(a)) for f, a in zip(first, area)]
    return maps, records


def packed_runs(pixels):
    flat = pixels.ravel()
    ends = np.r_[np.flatnonzero(np.diff(flat)) + 1, len(flat)]
    pairs = np.column_stack((ends, flat[ends - 1])).astype("<u4")
    return base64.b64encode(pairs.tobytes()).decode("ascii")


def interior_point(pixels, value, bounds):
    mask = np.pad(pixels[bounds] == value, 1)
    distance = distance_transform_edt(mask)[1:-1, 1:-1]
    y, x = np.unravel_index(distance.argmax(), distance.shape)
    return [int(x + bounds[1].start), int(y + bounds[0].start)]


def visible_regions(lookup, ids):
    pixels = np.zeros(lookup.shape, dtype=np.int32)
    visible = lookup >= 0
    pixels[visible] = ids[lookup[visible]] + 1
    anchors = {i:interior_point(pixels, i + 1, bounds) for i, bounds in enumerate(find_objects(pixels)) if bounds}
    return dict(width=pixels.shape[1], height=pixels.shape[0], runs=packed_runs(pixels), anchors=anchors)
