"""Evaluate dimensional labels after prediction, using source face adjacency and area."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from classification import SPEC

NAMES = ("compact", "sweep", "plate")
EXPECTED = {"curved_tube":1, "ring":1, "branch":1, "bent_plate":2, "sphere":0}


def regions(surface, label):
    adjacency = surface.face_adjacency
    a, b = adjacency[label[adjacency[:, 0]] == label[adjacency[:, 1]]].T
    graph = coo_matrix((np.ones(len(a)), (a, b)), shape=(len(label),) * 2)
    _, ids = connected_components(graph, directed=False)
    area = np.bincount(ids, weights=surface.area_faces) / surface.area
    return ids, area


def regional_summary(surface, label, diameters):
    ids, sizes = regions(surface, label)
    area = surface.area_faces
    result = {"regions":len(sizes), "tiny_area":sizes[sizes < SPEC["checks"]["tiny_patch_area"]].sum()}
    for i, name in enumerate(NAMES):
        use = label == i
        result[name] = area[use].sum() / surface.area
        result[name + "_largest"] = sizes[np.unique(ids[use])].max(initial=0)
        result[name + "_diameter"] = np.average(diameters[use], weights=area[use]) if use.any() else None
    result["coverage"] = area[label >= 0].sum() / surface.area
    return result


def zones(name, surface):
    xyz = surface.triangles_center
    height = (xyz[:, 2] - surface.bounds[0, 2]) / surface.extents[2]
    lateral = (xyz[:, 0] - surface.bounds[0, 0]) / surface.extents[0]
    if name in EXPECTED or name == "rib":
        return [("whole", np.ones(len(xyz), bool), EXPECTED.get(name, 1))]
    if name == "bulb_sweep":
        return [("bulb", xyz[:, 2] < .09, 0), ("stem", xyz[:, 2] > .32, 1)]
    if name == "femur":
        return [("shaft", (.25 < height) & (height < .68), 1), ("head cap", (height >= .9) & (lateral >= .6), 0)]
    if name == "pelvis":
        return [("upper wing", (.68 < height) & (height < .90), 2)]
    if name == "scapula":
        return [("inferior body", (.18 < height) & (height < .48), 2)]
    raise ValueError(name)


def zone_results(name, surface, label):
    rows = []
    ids, _ = regions(surface, label)
    for zone, mask, target in zones(name, surface):
        correct = mask & (label == target)
        area = surface.area_faces
        weights = np.bincount(ids[correct], weights=area[correct])
        rows.append(dict(zone=zone, expected=NAMES[target], area=area[mask].sum() / surface.area,
                         correct=area[correct].sum() / area[mask].sum(),
                         largest=weights.max(initial=0) / area[mask].sum()))
    return rows


def boundaries(surface, label):
    edges = surface.face_adjacency_edges
    marked = np.ptp(label[surface.face_adjacency], axis=1) != 0
    return surface.vertices[edges[marked]].mean(axis=1)


def transition_change(surface, nominal, other):
    a, b = [boundaries(surface, label) for label in (nominal, other)]
    if not len(a) and not len(b):
        return 0.
    if not len(a) or not len(b):
        return None
    distances = np.r_[cKDTree(a).query(b)[0], cKDTree(b).query(a)[0]]
    return np.quantile(distances, .95) / np.linalg.norm(surface.extents)


def gate(row, zones):
    limits = SPEC["checks"]
    required = [z for z in zones if z["zone"] != "head cap"]
    accurate = all(z["correct"] >= limits["expected_area"] for z in required)
    coherent = all(z["largest"] >= limits["single_correct_region_area"] for z in required)
    shift = row["transition_p95"]
    return dict(target_area=accurate, coherent_region=coherent, full_coverage=row["coverage"] > 1 - 1e-8,
                fragmentation_ok=row["tiny_area"] <= limits["max_total_tiny_area"],
                stable_area=row["agreement"] >= limits["min_grid_agreement"],
                stable_boundary=shift is not None and shift <= limits["transition_p95_diagonal"])
