"""Evaluate each sweep, retaining operating-point face maps for visual review."""
import argparse
import json
from pathlib import Path

import numpy as np
from measurement import eligible_probes, experiment, frames, inspect_file, load_ma
from inventory import hash_file


def cached_result(folder, arm, setting, sample, cache):
    path = folder/arm/setting["file"]
    sha = hash_file(path)[0]
    if sha != setting["sha256"]:
        raise ValueError(f"Changed output: {path}")
    key = (sha, setting["method"] == "E10")
    if key not in cache:
        cache[key] = inspect_file(path,setting["method"],*sample)
    return cache[key]


def measurements(folder, record, lattices, coords, eligible):
    cache, rows = {}, []
    maps = {"eligible":eligible.sum(axis=1).astype(np.uint8)}
    for arm, settings in record["arms"].items():
        for setting in settings:
            score,lost = cached_result(folder,arm,setting,(lattices,coords,eligible),cache)
            rows.append(dict(arm=arm,**setting,**score))
            if setting["primary"]:
                maps[arm+"_"+setting["method"]] = lost
    return rows,maps


def evaluate(folder):
    surface, record, fields = experiment(folder)
    path = folder/"original.ma"
    original = load_ma(path)
    lattices = frames(surface,original,folder,record)
    coords,eligible = eligible_probes(surface,original,fields,lattices[-1])
    baseline,_ = inspect_file(path,"original",lattices,coords,eligible)
    rows,maps = measurements(folder,record,lattices,coords,eligible)
    np.savez_compressed(folder/"probe-loss.npz",**maps)
    data = dict(original=baseline,results=rows)
    (folder/"evaluation.json").write_bytes((json.dumps(data,indent=2)+"\n").encode())
    print(folder.name,len(rows),"settings evaluated on both grids",flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    evaluate(cli.parse_args().folder)
