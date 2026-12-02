"""Verify two completed Phase 2 runs and publish their source-face handoff."""
import argparse
import json
import shutil
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import numpy as np

from classification import SPEC
from dimensional_regions import ROUTES
from phase0 import load
from run import digest, write_csv


def verify(first, second):
    for file in ("metrics.csv", "zones.csv", "manifest.json"):
        if (first/file).read_bytes() != (second/file).read_bytes():
            raise ValueError(f"Replay mismatch: {file}")
    info = json.loads((first/"manifest.json").read_text())
    if {c["specimen"]: c["extractor"] for c in info["cases"]} != ROUTES:
        raise ValueError("Unexpected structural extractor assignment")
    for name in ROUTES:
        with np.load(first/(name+".npz")) as a, np.load(second/(name+".npz")) as b:
            if set(a.files) != set(b.files) or any(not np.array_equal(a[k], b[k]) for k in a.files):
                raise ValueError(f"Face-array replay mismatch: {name}")
    return info


def patch_rows(info, arrays):
    path = Path(info["surface"])
    if digest(path) != info["surface_sha256"]:
        raise ValueError(f"Source changed: {path}")
    area = load(path).area_faces
    for patch in np.unique(arrays["segments"]):
        faces = arrays["segments"] == patch
        votes = np.bincount(arrays["E17"][faces], weights=area[faces], minlength=3)
        ids = np.unique(arrays["region"][faces])
        if len(ids) != 1:
            raise ValueError("A native connected patch spans multiple output regions")
        yield dict(specimen=info["specimen"], patch=int(patch), region=int(ids[0]), area=votes.sum()/area.sum(),
                   dimension=int(votes.argmax()), **dict(zip(("compact","sweep","plate"), votes/votes.sum())))


def archive_cases(first, out, cases):
    rows = []
    with ZipFile(out/"face-labels.zip", "w") as archive:
        for info in cases:
            name = info["specimen"] + ".npz"
            path = first / name
            with np.load(path) as arrays:
                rows.extend(patch_rows(info, arrays))
            archive.writestr(ZipInfo(name), path.read_bytes(), ZIP_DEFLATED)
    write_csv(out/"patches.csv", rows)


def publish(first, second, out):
    info = verify(first, second)
    out.mkdir(parents=True, exist_ok=False)
    archive_cases(first, out, info["cases"])
    info.update(archive_sha256=digest(out/"face-labels.zip"), grids=[SPEC["grid"], SPEC["check_grid"]],
                replay="Two independent classifications matched on all face arrays, case metrics and zones.")
    for name in ("metrics.csv", "zones.csv"):
        shutil.copyfile(first/name, out/name)
    (out/"manifest.json").write_bytes((json.dumps(info, indent=2)+"\n").encode())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("first", "second", "out"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    publish(args.first, args.second, args.out)
