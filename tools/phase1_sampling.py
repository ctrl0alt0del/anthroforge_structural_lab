"""Separate site count from site distribution on one unchanged reference surface."""
from pathlib import Path
import argparse

import numpy as np
from phase0 import load, samples
from phase1_extract import voronoi


def positions(surface, count, policy, seed):
    rng = np.random.default_rng(seed)
    if policy == "area":
        return samples(surface, count, rng)
    ids = rng.choice(len(surface.faces), size=count)
    weights = rng.dirichlet(np.ones(3), count)
    return np.einsum("ij,ijk->ik", weights, surface.triangles[ids])


def run(root):
    for source in sorted(Path("benchmarks/phase0-v2/meshes").glob("*/baseline.obj")):
        surface = load(source)
        for count in (1024, 2048):
            for policy in ("area", "face"):
                folder = root / f"{policy}-{count}" / source.parent.name
                folder.mkdir(parents=True, exist_ok=False)
                sites = positions(surface, count, policy, 20261201)
                np.save(folder/"sites.npy", sites)
                voronoi(surface, folder, sites)
                print(folder, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
