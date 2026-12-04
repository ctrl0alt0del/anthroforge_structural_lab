"""Fit shared rim/junction controls and chart interiors in fixed local material domains."""
import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.optimize import lsq_linear
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import laplacian
from scipy.sparse.linalg import spsolve
from charts import boundary, parameterize
from common import incidence
from phase0 import mesh
from intersections import intersection_report
from phase1_extract import signed_distance
from plate_domains import boundary_curves, curve_weights, domains


def influence(uv, faces, fixed, smooth):
    unknown = np.setdiff1d(np.arange(len(uv)), fixed)
    result = np.zeros((len(uv), len(fixed)))
    result[fixed] = np.eye(len(fixed))
    if not len(unknown):
        return result
    if smooth:
        rbf = RBFInterpolator(uv[fixed], np.eye(len(fixed)), kernel="thin_plate_spline")
        result[unknown] = rbf(uv[unknown])
    else:
        a, b = incidence(faces)[0].T
        graph = coo_matrix((np.ones(2*len(a)), (np.r_[a,b], np.r_[b,a])), shape=(len(uv),)*2)
        matrix = laplacian(graph).tocsc()
        result[unknown] = spsolve(matrix[unknown][:,unknown], -matrix[unknown][:,fixed].toarray())
    return result


def weighted_controls(fixed_ids, weights):
    keys = sorted({k for i in fixed_ids for k in weights[i]})
    boundary_map = np.zeros((len(fixed_ids), len(keys)))
    lookup = {v: i for i, v in enumerate(keys)}
    for i, vertex in enumerate(fixed_ids):
        for k, w in weights[vertex].items():
            boundary_map[i, lookup[k]] = w
    return np.array(keys), boundary_map


def local_fit(values, vertices, faces, rim, weights, budget, smooth):
    fixed = list(rim)
    uv = parameterize(values[vertices, :3], faces, "uniform")
    while True:
        keys, mix = weighted_controls(vertices[fixed], weights)
        transform = influence(uv, faces, fixed, smooth) @ mix
        delta = values[vertices] - transform @ values[keys]
        errors = np.maximum(np.linalg.norm(delta[:, :3], axis=1), abs(delta[:, 3]))
        errors[fixed] = 0.
        i = int(errors.argmax())
        if not smooth or errors[i] <= budget:
            return keys, transform
        fixed.append(i)
        weights[vertices[i]] = {vertices[i]: 1.}


def fit_patch(values, faces, weights, budget, smooth):
    vertices, local = np.unique(faces, return_inverse=True)
    triangles = local.reshape(-1, 3)
    rim = np.flatnonzero([i in weights for i in vertices])
    interior = np.setdiff1d(np.arange(len(vertices)), rim)
    if not len(interior):
        return
    keys, transform = local_fit(values, vertices, triangles, rim, weights, budget, smooth)
    for i in interior:
        weights[vertices[i]] = {k: float(w) for k, w in zip(keys, transform[i]) if abs(w) > 1e-12}


def handle_roles(faces, ids):
    edges, _, counts = incidence(faces)
    junction = set(edges[counts > 2].ravel())
    rim = set(edges[counts == 1].ravel())
    return ["Junction" if k in junction else "Rim" if k in rim else "Interior" for k in ids]


def encode_plate(values, faces, parts, weights):
    ids = sorted({k for row in weights.values() for k in row})
    index = {k:i for i,k in enumerate(ids)}
    rows = [[[index[k], float(w)] for k,w in sorted(weights[v].items())] for v in range(len(values))]
    return dict(kind="plate", controls=values[ids].tolist(), roles=handle_roles(faces, ids),
                input_vertices=list(map(int, ids)), weights=rows, faces=faces.tolist(), panels=[a.tolist() for a in parts])


def plate_fit(medial, limit, budget, required=()):
    xyz, faces, _, _, radii = medial
    parts = domains(xyz, faces, limit)
    values, weights = np.column_stack((xyz, radii)), {k:{k:1.} for k in required}
    for curve in boundary_curves(faces, parts, required):
        weights.update(curve_weights(curve, values, budget))
    for part in parts:
        fit_patch(values, faces[part], weights, budget, limit is None)
    missing = set(range(len(xyz))) - set(weights)
    weights.update({k: {k: 1.} for k in missing})
    return dict(encode_plate(values, faces, parts, weights), free=medial[2].tolist(), sites=medial[3].tolist())


def collapsed(xyz, faces):
    tri = xyz[faces]
    area = np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
    return np.flatnonzero(area <= np.linalg.norm(np.ptp(xyz,axis=0))**2*1e-12)


def anchors_for_defects(fitted, original):
    xyz, faces = fitted[:2]
    edges = intersection_report(mesh(xyz,faces))["examples"]
    groups = list(faces[np.asarray(edges,int).ravel()]) + list(faces[collapsed(xyz,faces)])
    delta = np.linalg.norm(xyz-original[0],axis=1)
    return {int(ids[np.argmax(delta[ids])]) for ids in groups if delta[ids].max()>1e-12}


def constrained_plate(medial, budget):
    pinned = set()
    while True:
        p = plate_fit(medial, None, budget, pinned)
        extra = anchors_for_defects(plate_model(p), medial) - pinned
        if not extra:
            return p
        pinned.update(extra)


def plate_model(p):
    controls = np.array(p["controls"])
    values = np.array([sum((w * controls[k] for k,w in row)) for row in p["weights"]])
    if np.any(values[:, 3] < -1e-12):
        raise ValueError("The fitted field contains a negative medial radius.")
    values[:, 3] = np.maximum(values[:, 3], 0.)
    return values[:, :3], np.array(p["faces"]), np.array(p["free"], int).reshape(-1, 2), np.array(p["sites"], int), values[:, 3]


def radius_fit(p, target):
    xyz = plate_model(p)[0]
    radii = np.maximum(0., -signed_distance(target)(xyz))
    entries = [(i,k,w) for i,row in enumerate(p["weights"]) for k,w in row]
    i,k,w = zip(*entries)
    matrix = coo_matrix((w,(i,k)),shape=(len(xyz), len(p["controls"]))).tocsr()
    fit = lsq_linear(matrix,radii,bounds=(0.,np.inf))
    if not fit.success:
        raise ValueError("Medial radius fit did not converge.")
    return dict(p, controls=[[*c[:3],float(r)] for c,r in zip(p["controls"],fit.x)])
