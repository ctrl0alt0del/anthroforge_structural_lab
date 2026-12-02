"""Run E07–E13 on one classified bone, both with and without native patch guidance."""
import argparse
import json
from pathlib import Path

import numpy as np

from boundary_inputs import CURRENT, ROUTES, centre_groups, read_case
from inventory import hash_file
from methods import outputs, signals
from phase2_branches import terminal_branches


def run_arm(folder, groups, shared):
    folder.mkdir()
    rows = []
    for key, setting, path, primary in outputs(folder, shared[0], groups, *shared[1:]):
        rows.append(dict(method=key, setting=setting, primary=primary, file=path.name, sha256=hash_file(path)[0]))
    return rows


def run(name, out):
    folder = out/name
    folder.mkdir(parents=True, exist_ok=False)
    info, surface, model, fields = read_case(name,folder)
    groups, empty = centre_groups(surface,model,fields)
    np.savez_compressed(folder/"centre-groups.npz",**groups)
    values, clouds = signals(surface,model,folder)
    branches = terminal_branches(folder/"original.ma",np.linalg.norm(surface.extents))
    cases = {key:run_arm(folder/key,ids,(model,values,clouds,branches)) for key,ids in groups.items()}
    record = dict(input=info, phase2_sha256=hash_file(CURRENT/"face-labels.zip")[0], unowned_centres=empty, arms=cases)
    (folder/"experiment.json").write_bytes((json.dumps(record,indent=2)+"\n").encode())
    print(name, {k:len(v) for k,v in cases.items()},flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out",type=Path)
    cli.add_argument("bone",choices=ROUTES)
    args = cli.parse_args()
    run(args.bone,args.out)
