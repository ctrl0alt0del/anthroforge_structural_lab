"""Digital grow/recompute/shrink scale axis on a finite set of lattice centers."""
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree

from medial_volume import voxelize
from phase1_fidelity import grid


def maximal_balls(mask):
    points = np.argwhere(mask)
    if not len(points):
        return np.empty((0,4))
    squared = np.rint(distance_transform_edt(mask)[mask]**2).astype(int)
    radii = np.sqrt(squared)
    keep = np.ones(len(points), dtype=bool)
    for value in np.unique(squared)[::-1]:
        sources = (squared == value) & keep
        smaller = np.flatnonzero((squared < value) & keep)
        if sources.any() and len(smaller):
            distance = cKDTree(points[sources]).query(points[smaller])[0]
            keep[smaller[distance + radii[smaller] <= np.sqrt(value)+1e-10]] = False
    return np.column_stack((points[keep], radii[keep]))


def scale_axis(model, surface, resolution, scale):
    points, faces, edges, isolated, radii = model
    grown = np.column_stack((points, radii*scale))
    origin, pitch, shape = grid(surface, grown, resolution)
    grown[:,:3] -= origin
    mask = voxelize(shape, grown/pitch, faces, edges, isolated)
    balls = maximal_balls(mask)
    balls[:,:3] = balls[:,:3]*pitch + origin
    balls[:,3] = np.maximum(0,balls[:,3]-1e-8)*pitch/scale
    return balls, pitch, int(mask.sum())


def scale_support(original, axes):
    support = np.zeros(len(original))
    for balls, pitch in axes:
        if len(balls):
            distance = cKDTree(balls).query(original)[0]
            support += np.exp(-distance/(pitch+.15*original[:,3]))
    return support/len(axes)
