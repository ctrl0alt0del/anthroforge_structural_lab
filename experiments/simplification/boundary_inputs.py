"""Read the final Phase 2 face map and the exact structural file it indexes."""
import io
import sys
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"experiments/phase3")]
from dimensional_regions import CURRENT, ROUTES, manifest
from inventory import hash_file
from phase0 import load
from render import load_ma


def read_case(name, folder):
    info = next(r for r in manifest(CURRENT) if r["specimen"] == name)
    path, medial = ROOT/info["surface"], folder/"original.ma"
    with ZipFile(ROOT/info["medial_archive"]) as archive:
        medial.write_bytes(archive.read(info["medial_member"]))
    for file, key in ((path, "surface_sha256"), (medial, "medial_sha256")):
        if hash_file(file)[0] != info[key]:
            raise ValueError(f"Changed input: {file}")
    if info["extractor"] != ROUTES[name]:
        raise ValueError(f"Unexpected extractor for {name}")
    with ZipFile(CURRENT/"face-labels.zip") as archive:
        with np.load(io.BytesIO(archive.read(name+".npz"))) as saved:
            fields = {key:saved[key] for key in ("dimension","region","segments","centre_index")}
    return info, load(path), load_ma(medial), fields


def centre_groups(surface, model, fields):
    owner, patches = fields["centre_index"], fields["segments"]
    regions = fields["region"]
    bins = int(patches.max()+1)
    votes = np.bincount(owner*bins+patches, weights=surface.area_faces, minlength=len(model[0])*bins)
    votes = votes.reshape(-1, bins)
    patch_regions = np.array([np.unique(regions[patches == p]).item() for p in range(bins)])
    totals = np.stack([votes[:,patch_regions == r].sum(axis=1) for r in range(regions.max()+1)], axis=1)
    dim_region = totals.argmax(axis=1)
    patch = np.where(patch_regions[None,:] == dim_region[:,None], votes, -1).argmax(axis=1)
    empty = votes.sum(axis=1) == 0
    if empty.any():
        closest = cKDTree(surface.triangles_center).query(model[0][empty])[1]
        dim_region[empty], patch[empty] = regions[closest], patches[closest]
    return {"regions":dim_region, "patches":patch}, int(empty.sum())
