"""Independent sphere significance measurements on the original medial complex."""
import numpy as np
from numba import njit
from scipy.spatial.distance import cdist
from scipy.stats import rankdata

from medial_volume import bounds, contains, power, reference_mask
from phase0 import samples
from phase1_fidelity import grid


def simplices(model):
    _, faces, free, isolated, _ = model
    return np.vstack((faces, np.column_stack((free,free[:,1])), np.repeat(isolated[:,None],3,axis=1)))


def closed_simplices(model):
    points, faces, free, _, _ = model
    pairs = np.vstack((free,faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]))
    edges = np.unique(np.sort(pairs,axis=1),axis=0)
    ids = np.arange(len(points))
    return np.vstack((faces,np.column_stack((edges,edges[:,1])),np.repeat(ids[:,None],3,axis=1)))


def coverage(surface, balls, count, seed):
    probes = samples(surface, count, np.random.default_rng(seed))
    owners = []
    for group in np.array_split(probes, 64):
        residual = np.abs(cdist(group,balls[:,:3])-balls[:,3])
        owners.extend(np.argmin(residual,axis=1))
    return np.bincount(owners,minlength=len(balls))/len(probes)


@njit(cache=True)
def common_owners(slot, ids):
    if slot[0] == -2:
        slot[:] = ids
        for k in range(1,3):
            if ids[k] in ids[:k]:
                slot[k] = -1
    else:
        for k in range(3):
            if slot[k] >= 0 and slot[k] not in ids:
                slot[k] = -1


@njit(cache=True)
def ownership_box(slots, balls, ids):
    simplex = balls[ids]
    a, b, c = simplex
    u, v = b-a, c-a
    uu, vv, uv = power(u,u), power(v,v), power(u,v)
    lo = np.maximum(0,np.ceil(bounds(simplex,-1)).astype(np.int64))
    hi = np.minimum(np.array(slots.shape[:3])-1,np.floor(bounds(simplex,1)).astype(np.int64))
    for i in range(lo[0],hi[0]+1):
        for j in range(lo[1],hi[1]+1):
            for k in range(lo[2],hi[2]+1):
                slot = slots[i,j,k]
                if np.any(slot != -1) and contains(np.array([i,j,k,0.]),a,u,v,uu,vv,uv):
                    common_owners(slot,ids)


@njit(cache=True)
def ownership(shape, balls, cells):
    slots = np.full((shape[0],shape[1],shape[2],3),-2,np.int32)
    for ids in cells:
        ownership_box(slots,balls,ids)
    return slots


def removal_error(surface, model, balls, resolution):
    origin, pitch, shape = grid(surface, balls, resolution)
    scaled = balls.copy()
    scaled[:,:3] -= origin
    slots = ownership(shape, scaled/pitch, closed_simplices(model))
    expected = reference_mask(surface,origin,pitch,shape)
    weights = np.where(expected,1,-1)
    delta = np.zeros(len(balls), dtype=np.int64)
    for column in np.moveaxis(slots,-1,0):
        hit = column >= 0
        np.add.at(delta,column[hit],weights[hit])
    return delta/max(1,expected.sum())


def scores(surface, model, balls, persistence, protocol):
    values = dict(E08=balls[:,3]/max(balls[:,3].max(),1e-15),
                  E09=coverage(surface,balls,protocol["surface_samples"],protocol["seed"]), E11=persistence,
                  E12=removal_error(surface,model,balls,protocol["score_resolution"]))
    values["E13"] = np.mean([rankdata(v)/len(v) for v in values.values()],axis=0)
    return values
