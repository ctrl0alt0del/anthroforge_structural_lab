"""E10 sensitivity: keep balls owning positive lattice power cells of the grown solid."""
import argparse
from pathlib import Path
import numpy as np
from numba import njit

from phase0 import load, write_json
from phase1_fidelity import grid
from phase2_e07 import read_json
from phase2_suite import sat_measure
from render import load_ma


@njit(cache=True)
def stamp_winner(best, owner, center, weight, index):
    radius = int(np.sqrt(weight))+1
    lower = np.maximum(center-radius,0)
    upper = np.minimum(center+radius+1,np.array(best.shape))
    for i in range(lower[0],upper[0]):
        for j in range(lower[1],upper[1]):
            rest = weight-(i-center[0])**2-(j-center[1])**2
            for k in range(lower[2],upper[2]):
                score = rest-(k-center[2])**2
                if score > best[i,j,k]:
                    best[i,j,k],owner[i,j,k] = score,index


@njit(cache=True)
def power_cells(shape, centers, weights, order):
    best = np.zeros(shape,np.int32)
    owner = np.full(shape,-1,np.int32)
    for i in order:
        stamp_winner(best,owner,centers[i],weights[i],i)
    return owner


def reduced_axis(balls, surface, model, resolution, scale):
    original = np.column_stack((model[0],model[-1]*scale))
    origin,pitch,shape = grid(surface,original,resolution)
    centers = np.rint((balls[:,:3]-origin)/pitch).astype(np.int64)
    weights = np.rint((balls[:,3]*scale/pitch)**2).astype(np.int64)
    order = np.argsort(-weights,kind="stable")
    winners = power_cells(shape,centers,weights,order)
    ids = np.unique(winners[winners>=0])
    return balls[ids],int(np.count_nonzero(winners>=0))


def run(folder):
    case = read_json(folder/"record.json")
    model = load_ma(folder/"original.ma")
    surface = load(Path(case["reference"]))
    metrics = []
    with np.load(folder/"scale-axes.npz") as archive:
        for row in case["E10"]:
            n,s = row["resolution"],row["scale"]
            balls,covered = reduced_axis(archive[f"r{n}_s{s}"],surface,model,n,s)
            if covered != row["grown_voxels"]:
                raise ValueError("Power-cell reduction changed the grown union")
            metrics.append(sat_measure(surface,model,balls,n,s))
    write_json(folder/"E10-power-cells.json",metrics)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run",type=Path)
    for file in sorted(cli.parse_args().run.glob("*-baseline/record.json")):
        run(file.parent)
