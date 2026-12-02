"""Anatomy-independent dimensional scores and surface-adjacency regularization."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
from scipy.special import entr

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from medial_volume import reference_mask

SPEC = json.loads(Path(__file__).with_name("protocol.json").read_text(encoding="utf8"))


def connectivity(model):
    points, faces, edges, _, _ = model
    dimension = np.zeros(len(points), dtype=int)
    dimension[edges.ravel()] = 1
    dimension[faces.ravel()] = 2
    return np.eye(3)[dimension]


def solid_samples(surface, resolution, shift):
    pitch = np.linalg.norm(surface.extents) / resolution
    origin = surface.bounds[0] - (2 + shift) * pitch
    shape = tuple(np.ceil((surface.bounds[1] - origin) / pitch).astype(int) + 3)
    mask = reference_mask(surface, origin, pitch, shape)
    return origin + pitch * np.argwhere(mask)


def saliency(spans):
    short, middle, long = spans.T
    scores = np.stack((short, long - middle, middle - short), axis=-1)
    return scores / np.maximum(long[..., None], 1e-15)


def neighborhood(points, diameter, need_extents=True):
    centered = points - points.mean(axis=0)
    eigenvalues, axes = np.linalg.eigh(centered.T @ centered / len(centered))
    pca = saliency(np.sqrt(np.maximum(eigenvalues, 0)))
    if not need_extents:
        return pca, None
    widths = np.sort(np.diff(np.quantile(centered @ axes, [.05, .95], axis=0), axis=0)[0])
    widths[0] = min(widths[0], diameter)
    return pca, saliency(widths)


def scale_scores(cloud, model, diagonal):
    centres, _, _, _, radius = model
    tree = cKDTree(cloud)
    levels = np.full((len(centres), len(SPEC["radii"]), 3), np.nan)
    extents = np.full((len(centres), 3), np.nan)
    for j, fraction in enumerate(SPEC["radii"]):
        for i, center in enumerate(centres):
            ids = tree.query_ball_point(center, diagonal * fraction)
            if len(ids) >= SPEC["min_samples"]:
                levels[i, j], width = neighborhood(cloud[ids], 2 * radius[i], j == len(SPEC["radii"]) - 1)
                if j == len(SPEC["radii"]) - 1:
                    extents[i] = width
    return levels, extents


def multiscale(levels):
    available = np.isfinite(levels).all(axis=2)
    entropy = np.where(available, entr(levels).sum(axis=2), np.inf)
    scale = entropy.argmin(axis=1)
    best = levels[np.arange(len(levels)), scale]
    return best, np.where(available.any(axis=1), scale, -1)


def labels(scores):
    valid = np.isfinite(scores).all(axis=1)
    return np.where(valid, np.argmax(np.nan_to_num(scores), axis=1), -1).astype(np.int8)


def named_segments(scores, ids, area):
    valid = np.isfinite(scores).all(axis=1)
    weight = np.bincount(ids, weights=area * valid, minlength=ids.max() + 1)
    sums = np.zeros((len(weight), 3))
    np.add.at(sums, ids[valid], scores[valid] * area[valid, None])
    return (sums / np.where(weight > 0, weight, np.nan)[:, None])[ids]


def combine(fields):
    stack = np.stack(fields, axis=1)
    weight = np.array(SPEC["weights"]) * np.isfinite(stack).all(axis=2)
    summed = (np.nan_to_num(stack) * weight[:, :, None]).sum(axis=1)
    return summed / np.maximum(weight.sum(axis=1, keepdims=True), 1e-15)


def surface_graph(surface):
    a, b = surface.face_adjacency.T
    rows, cols = np.r_[a, b], np.r_[b, a]
    shape = (len(surface.faces),) * 2
    return coo_matrix((np.ones(len(rows)), (rows, cols)), shape=shape).tocsr()


def face_colors(graph):
    color = np.full(graph.shape[0], -1, dtype=int)
    for i in range(len(color)):
        neighbors = graph.indices[graph.indptr[i]:graph.indptr[i + 1]]
        used = set(color[neighbors])
        color[i] = next(c for c in range(len(neighbors) + 1) if c not in used)
    return [np.flatnonzero(color == c) for c in range(color.max() + 1)]


def regularize(unary, groups):
    state = unary.argmax(axis=1)
    for step in range(1, SPEC["iterations"] + 1):
        changes = 0
        for ids, neighbors in groups:
            value = unary[ids] + SPEC["potts"] * (neighbors @ np.eye(3)[state])
            best = value.argmax(axis=1)
            win = value[np.arange(len(ids)), best] > value[np.arange(len(ids)), state[ids]] + 1e-12
            changes += int(win.sum())
            state[ids[win]] = best[win]
        if changes == 0:
            break
    return state.astype(np.int8), {"sweeps": step, "converged": changes == 0}


def classify(surface, model, owner, segments, groups, resolution, shift):
    cloud = solid_samples(surface, resolution, shift)
    levels, extent = scale_scores(cloud, model, np.linalg.norm(surface.extents))
    best, scales = multiscale(levels)
    fixed = levels[:, 1][owner]
    native = named_segments(fixed, segments, surface.area_faces)
    fields = [connectivity(model)[owner], best[owner], extent[owner], native]
    unary = combine(fields)
    result = {k: labels(s) for k, s in zip(("E14","E15","E16","E17","E18"), (fields[0],fixed,*fields[1:]))}
    result["E19"], info = regularize(unary, groups)
    result["E19_unregularized"] = labels(unary)
    info.update(volume_samples=len(cloud), scale_unresolved=int((scales < 0).sum()))
    return result, scales, info, levels
