"""Source-face dimensions and patch boundaries shared by simplification and parameterization."""
import io
import json
import zipfile
from pathlib import Path

import numpy as np
from inventory import hash_file
from metrics import regions
from phase0 import load

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "benchmarks/phase3"
CURRENT = ROOT / "benchmarks/dimensional-classification"
ROUTES = {"rib": "cgal", "femur": "cgal", "pelvis": "mattopo", "scapula": "mattopo"}


def voted(labels, patches, area):
    if not np.isin(labels, [0, 1, 2]).all():
        raise ValueError("Unresolved dimension evidence")
    totals = np.bincount(3*patches + labels, weights=area, minlength=3*(patches.max()+1)).reshape(-1, 3)
    used = totals[patches]
    if np.any((used == used.max(axis=1, keepdims=True)).sum(axis=1) != 1):
        raise ValueError("Tied dimension vote")
    return used.argmax(axis=1)


def classification(info, surface, surface_sha256, base=BASE):
    if surface_sha256 != info["surface_sha256"] or len(surface.faces) != info["faces"]:
        raise ValueError("Classification requires the original source faces")
    with zipfile.ZipFile(base / "face-labels.zip") as archive:
        with np.load(io.BytesIO(archive.read(info["specimen"] + ".npz"))) as data:
            patches = data["segments"]
            first, check = [voted(data[k], patches, surface.area_faces) for k in ("E17", "E17_check")]
    ids, areas = regions(surface, first)
    agreement = float(np.average(first == check, weights=surface.area_faces))
    return first, ids, patches, areas, agreement


def load_classified_surface(info):
    path = ROOT / info["surface"].replace(chr(92), "/")
    surface = load(path)
    return surface, classification(info, surface, hash_file(path)[0])


def source(info):
    surface, (first, ids, _, areas, agreement) = load_classified_surface(info)
    return surface, first, ids, areas, agreement


def manifest(base=BASE):
    info = json.loads((base/"manifest.json").read_text())
    if hash_file(base/"face-labels.zip")[0] != info["archive_sha256"]:
        raise ValueError("Changed face-label archive")
    return info["cases"]


def current_classification(name, surface, surface_sha256):
    base = CURRENT if name in ROUTES else BASE
    info = next(row for row in manifest(base) if row["specimen"] == name)
    if name in ROUTES and info["extractor"] != ROUTES[name]:
        raise ValueError(f"Unexpected structural extractor for {name}")
    return classification(info, surface, surface_sha256, base)
