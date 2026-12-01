"""Recompute the complete scapula and ridge experiments from their original medial inputs."""
import argparse
from pathlib import Path

import numpy as np

from phase0 import write_json
from phase2_e07 import read_json
from phase2_suite import run


def arrays_match(first, second):
    with np.load(first) as a, np.load(second) as b:
        return a.files==b.files and all(np.array_equal(a[k],b[k]) for k in a.files)


def verify(key, args):
    run(key,args.output,args.inputs,args.homology)
    a,b = (root/"-".join(key) for root in (args.output,args.reference))
    fresh,prior = (read_json(folder/"record.json") for folder in (a,b))
    for field in ("E10","experiments","original","repeated_E13_sha256","contraction_schedule"):
        if fresh[field]!=prior[field]:
            raise ValueError(f"{a.name} mismatch in {field}")
    for name in ("scale-axes.npz","scores.npz"):
        if not arrays_match(a/name,b/name):
            raise ValueError(f"{a.name} mismatch in {name}")
    return dict(all_measurements_identical=True,all_signals_identical=True,all_scale_axes_identical=True,
                half_sha256=fresh["repeated_E13_sha256"])


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("reference","inputs","output","homology"):
        cli.add_argument(name,type=Path)
    args = cli.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    cases = [("scapula","mattopo","baseline"),("plate_control","mattopo","ridge")]
    write_json(args.output/"verification.json",{"-".join(k):verify(k,args) for k in cases})
