"""Read the four accepted, hash-identified Phase 2/3 inputs."""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path
from zipfile import ZipFile, Path as Member

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"experiments"/name) for name in ("phase4", "simplification")]
from inputs import ROOT as LAB
from inventory import hash_file
from phase0 import load
from render import load_ma

BASE = LAB/"benchmarks/structural-simplification"


def npz(archive, member):
    with np.load(io.BytesIO(archive.read(member))) as data:
        return {k: data[k] for k in data.files}


def checked_ma(archive, member, digest):
    if hashlib.sha256(archive.read(member)).hexdigest() != digest:
        raise ValueError(f"Medial hash mismatch for {member}")
    return load_ma(Member(archive, member))


def case(name):
    meta = json.loads((BASE/"manifest.json").read_text())
    for filename, expected in meta["files_sha256"].items():
        if hash_file(BASE/filename)[0] != expected:
            raise ValueError(f"Changed Phase 3 file {filename}")
    info = meta["cases"][name]["input"]
    if hash_file(ROOT/info["surface"])[0] != info["surface_sha256"]:
        raise ValueError("Source surface hash mismatch")
    with ZipFile(ROOT/info["medial_archive"]) as archive:
        original = checked_ma(archive, info["medial_member"], info["medial_sha256"])
    with ZipFile(BASE/"source-fields.zip") as archive:
        fields, lineage = [npz(archive, name+"/"+s+".npz") for s in ("source","lineage")]
    return info, load(ROOT/info["surface"]), original, fields, lineage


def settings(name, primary=False):
    with (BASE/"sweep.csv").open(encoding="utf8", newline="") as stream:
        return [r for r in csv.DictReader(stream) if r["specimen"]==name and r["resolution"]=="216"
                and (not primary or r["primary"]=="True")]


def outputs(name, primary=False):
    with ZipFile(BASE/"geometry.zip") as archive:
        for row in settings(name,primary):
            sha = row["sha256"]
            yield row, checked_ma(archive,sha+".ma",sha)


def original_row(info):
    return dict(method="original",arm="baseline",setting="original",primary="True",sha256=info["medial_sha256"])


def write_rows(out, name, data):
    directory = Path(out)
    directory.mkdir(parents=True,exist_ok=True)
    keys = list(dict.fromkeys(k for row in data for k in row))
    with (directory/name).open("w",newline="",encoding="utf8") as file:
        writer = csv.DictWriter(file,fieldnames=keys,lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)
