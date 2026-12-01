"""Repeat E07 on the expanded Phase 2 control set and verify face/topology retention."""
import argparse
from pathlib import Path
import numpy as np
from phase0 import load, write_json
from phase2_branches import removals, terminal_branches, write_reduced
from phase2_e07 import FRACTIONS, read_json
from phase2_suite import measurement


def length_check(folder, homology):
    record = read_json(folder/"record.json")
    source,reference = folder/"original.ma",Path(record["reference"])
    branches = terminal_branches(source,np.linalg.norm(load(reference).extents))
    known, rows = {():record["original"]}, []
    for fraction in FRACTIONS:
        ids,count = removals(branches,fraction)
        if tuple(ids) not in known:
            out = folder/f"E07-{int(100*fraction)}.ma"
            write_reduced(source,out,ids)
            known[tuple(ids)] = measurement(reference,out,homology)
        rows.append(dict(cutoff=fraction,removed=count,**known[tuple(ids)]))
    write_json(folder/"E07.json",rows)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run",type=Path)
    cli.add_argument("--homology",required=True,type=Path)
    args = cli.parse_args()
    for file in sorted(args.run.glob("*/record.json")):
        if not (file.parent/"E07.json").exists():
            length_check(file.parent,args.homology)
