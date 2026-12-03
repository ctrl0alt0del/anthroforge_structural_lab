"""Fit a coarse carrier to the source using surface samples, stroke targets and differential coordinates."""
import numpy as np
from scipy.sparse import coo_matrix, diags, eye
from scipy.sparse.linalg import spsolve
from trimesh.triangles import points_to_barycentric
from common import closest, incidence
from rim_fair import offenders, safe_move, stroke_update


def samples(model):
    xyz, faces, _, _, field = model
    data = np.column_stack((xyz, field))[faces]
    weights = np.vstack((np.eye(3), np.ones(3) / 3))
    probes = (weights @ data).reshape(-1, 4)
    tri = xyz[faces]
    area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    return probes, np.repeat(area / area.sum() / len(weights), len(weights))


def correspondences(points, faces, target):
    _, ids, nearest = closest(target[:, :3], points, faces)
    vertices = faces[ids]
    bary = points_to_barycentric(points[vertices], nearest, method="cross")
    rows = np.repeat(np.arange(len(vertices)), 3)
    return coo_matrix((bary.ravel(), (rows, vertices.ravel())), shape=(len(vertices), len(points))).tocsr()


def differential(faces, count):
    edges = incidence(faces)[0]
    rows = np.repeat(np.arange(len(edges)), 2)
    matrix = coo_matrix((np.tile([-1., 1.], len(edges)), (rows, edges.ravel())), shape=(len(edges), count))
    return (matrix.T @ matrix).tocsr()


def residual_weights(delta, mass):
    error2 = np.maximum((delta[:, :3] ** 2).sum(axis=1), delta[:, 3] ** 2)
    mean = np.sum(mass * error2)
    weights = mass * (1. + error2 / max(mean, 1e-30))
    return weights / weights.sum()


def increment(data, reference, target, mass, paths, scale, system):
    faces, smooth, mobile, wire = system
    basis = correspondences(data[:, :3], faces, target)
    residual = target - basis @ data
    weighted = basis.T @ diags(residual_weights(residual, mass) * len(data))
    fidelity = weighted @ basis
    fair = np.zeros_like(data)
    fair[:, :3] = requests(data[:, :3], paths, scale)
    rhs = weighted @ residual + wire[:, None] * fair - smooth @ (data - reference)
    matrix = (fidelity + smooth + diags(wire) + eye(len(data))).tocsr()
    step = np.zeros_like(data)
    if len(mobile):
        step[mobile] = spsolve(matrix[mobile][:, mobile], rhs[mobile])
    return step


def limited(reference, proposal, scale):
    shift = proposal - reference
    cost = np.maximum(np.linalg.norm(shift[:, :3], axis=1), abs(shift[:, 3]))
    shift *= np.minimum(1., scale / np.maximum(cost, 1e-20))[:, None]
    return reference + shift


def fitting_system(model, paths):
    xyz, faces, free, isolated, _ = model
    mobile = np.setdiff1d(np.arange(len(xyz)), np.union1d(np.asarray(free).ravel(), isolated))
    wire = np.zeros(len(xyz))
    if paths:
        wire[np.unique(np.concatenate(paths))] = 1.
    return faces, differential(faces, len(xyz)), mobile, wire


def register(source, model, paths, scale):
    reference = np.column_stack((model[0], model[-1]))
    data = reference.copy()
    target, mass = samples(source)
    system = fitting_system(model, paths)
    for _ in range(5):
        step = increment(data, reference, target, mass, paths, scale, system)
        updated = limited(reference, data + step, scale)
        data[:, :3] = safe_positions(reference[:, :3], updated[:, :3] - reference[:, :3], model[1])
        data[:, 3] = np.maximum(updated[:, 3], 0.)
    return data[:, :3].copy(), data[:, 3].copy()


def requests(points, paths, scale):
    shift = np.zeros_like(points)
    counts = np.zeros(len(points))
    for path in paths:
        closed = path[0] == path[-1]
        seq = np.r_[path[-2], path, path[1]] if closed else path
        delta = stroke_update(points[seq], 2 * scale)
        ids = seq[1:-1]
        if closed:
            ids, delta = ids[:-1], delta[:-1]
        np.add.at(shift, ids, delta)
        np.add.at(counts, ids, 1)
    return shift / np.maximum(counts, 1)[:, None]


def safe_positions(points, move, faces):
    candidate = points + move
    for _ in range(16):
        ids = offenders(points, candidate, faces)
        if not len(ids):
            return candidate
        candidate[ids] = (points[ids] + candidate[ids]) / 2
    return safe_move(points, candidate, faces)
