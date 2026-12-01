"""Measure the solid represented by a .ma in the unchanged benchmark input frame."""
import argparse
from pathlib import Path

import numpy as np
from scipy import ndimage
from skimage.measure import euler_number
from phase0 import load, mesh, distance, write_json
from inventory import hash_file
from render import load_ma
from medial_volume import reference_mask, voxelize, surface_from_mask


def grid(surface, balls, resolution):
    pitch = np.linalg.norm(surface.extents) / resolution
    lower = np.minimum(surface.bounds[0], (balls[:,:3] - balls[:,3:]).min(axis=0))
    upper = np.maximum(surface.bounds[1], (balls[:,:3] + balls[:,3:]).max(axis=0))
    origin = surface.bounds[0] + (np.floor((lower-surface.bounds[0])/pitch)-2)*pitch
    shape = np.ceil((upper-origin)/pitch).astype(int) + 3
    return origin, pitch, tuple(shape)


def chords(mask):
    padded = np.pad(mask, ((0,0), (0,0), (1,1)))
    transitions = np.diff(padded.astype(np.int8), axis=2)
    x, y, start = np.where(transitions == 1)
    end = np.where(transitions == -1)[2]
    return x, y, start, end


def thickness_errors(actual, predicted, axis):
    a = np.moveaxis(actual, axis, -1)
    b = np.moveaxis(predicted, axis, -1)
    x, y, start, end = chords(b)
    spans = np.zeros(b.shape, dtype=np.int32)
    for i, j, lo, hi in zip(x,y,start,end):
        spans[i,j,lo:hi] = hi-lo
    x, y, start, end = chords(a)
    observed = spans[x, y, (start+end-1)//2]
    return abs(observed - (end-start)) / (end-start)


def holes(mask, axis):
    silhouette = mask.any(axis=axis)
    return ndimage.binary_fill_holes(silhouette) & ~silhouette


def opening(reference, predicted):
    candidates = [holes(reference, i) for i in range(3)]
    axis = max(range(3), key=lambda i: candidates[i].sum())
    labels, n = ndimage.label(candidates[axis])
    if not n:
        return None
    region = labels == (1 + np.argmax(np.bincount(labels.ravel())[1:]))
    other = holes(predicted, axis)
    return dict(axis=axis, reference_pixels=int(region.sum()),
                reference_opening_covered=float((region & other).sum()/region.sum()))


def voxel_betti(mask):
    components = ndimage.label(mask, structure=np.ones((3, 3, 3), bool))[1]
    outside = np.pad(~mask, 1, constant_values=True)
    voids = ndimage.label(outside)[1] - 1
    tunnels = components + voids - euler_number(mask, connectivity=3)
    return [int(components), int(tunnels), int(voids)]


def measure(reference, mask, origin, pitch):
    expected = reference_mask(reference, origin, pitch, mask.shape)
    errors = np.concatenate([thickness_errors(expected, mask, i) for i in range(3)])
    result = dict(iou=float((expected & mask).sum()/(expected | mask).sum()),
                  chord_relative_error_median=float(np.median(errors)),
                  chord_relative_error_p95=float(np.quantile(errors,.95)),
                  projected_hole=opening(expected, mask), occupied=int(mask.sum()),
                  reference_voxel_betti=voxel_betti(expected), solid_voxel_betti=voxel_betti(mask))
    if mask.any():
        reconstruction = surface_from_mask(mask, origin, pitch)
        result.update(distance(reference, reconstruction, 20261201, 4096))
    return result


def evaluate(source, medial, resolution):
    surface = load(source)
    centres, faces, edges, isolated, radii = load_ma(medial)
    _, basis = np.linalg.eigh(np.cov(surface.vertices.T))
    if np.linalg.det(basis) < 0:
        basis[:,0] *= -1
    reference = mesh(surface.vertices @ basis, surface.faces)
    balls = np.column_stack((centres @ basis, radii))
    origin, pitch, shape = grid(reference, balls, resolution)
    balls[:,:3] -= origin
    if np.prod(shape, dtype=float) > 50_000_000:
        return dict(resolution=resolution, status="domain_exceeds_50M_voxels", dimensions=list(map(int,shape)))
    mask = voxelize(shape, balls/pitch, faces, edges, isolated)
    return dict(resolution=resolution, pitch=pitch, shape=list(map(int,shape)),
                **measure(reference, mask, origin, pitch))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("surface", type=Path)
    parser.add_argument("medial", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--resolution", type=int, default=144)
    args = parser.parse_args()
    result = evaluate(args.surface, args.medial, args.resolution)
    write_json(args.output, dict(**result, surface_sha256=hash_file(args.surface)[0],
                                 medial_sha256=hash_file(args.medial)[0]))
