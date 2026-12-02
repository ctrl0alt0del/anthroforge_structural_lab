"""Run the four requested Phase 2 structural inputs through E17 and the native patch vote."""
import argparse
import io
import json
import platform
from importlib.metadata import version
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.spatial import cKDTree

from classification import SPEC, labels, scale_scores, solid_samples
from dimensional_regions import BASE, ROUTES, manifest, voted
from metrics import gate, regional_summary, regions, transition_change, zone_results
from phase0 import load
from phase2_e07 import archived_source
from render import load_ma
from run import archived_medial, digest, write_csv

def initial(surface, model, owner, resolution, shift):
    cloud = solid_samples(surface, resolution, shift)
    _, extents = scale_scores(cloud, model, np.linalg.norm(surface.extents))
    return labels(extents)[owner]


def reference(info):
    path = Path(info["surface"].replace(chr(92), "/"))
    if digest(path) != info["surface_sha256"]:
        raise ValueError(f"Source mesh changed: {path}")
    with ZipFile(BASE / "face-labels.zip") as archive:
        with np.load(io.BytesIO(archive.read(info["specimen"] + ".npz"))) as arrays:
            return load(path), arrays["segments"], arrays["E17"]


def classify_input(surface, model, patches):
    area = surface.area_faces
    owner = cKDTree(model[0]).query(surface.triangles_center)[1]
    first = initial(surface, model, owner, SPEC["grid"], 0)
    check = initial(surface, model, owner, SPEC["check_grid"], SPEC["grid_shift_pitch"])
    dimension, other = (voted(field, patches, area) for field in (first, check))
    ids, _ = regions(surface, dimension)
    return dict(E17=first, E17_check=check, segments=patches, centre_index=owner, region=ids,
                dimension=dimension, dimension_check=other)


def measure(name, surface, model, data, previous):
    area = surface.area_faces
    first, check = data["dimension"], data["dimension_check"]
    diameter = 2 * model[-1][data["centre_index"]] / np.linalg.norm(surface.extents)
    row = regional_summary(surface, first, diameter)
    row.update(agreement=np.average(first == check, weights=area), transition_p95=transition_change(surface, first, check))
    zones = zone_results(name, surface, first)
    flags = gate(row, zones)
    old = voted(previous, data["segments"], area)
    return dict(specimen=name, extractor=ROUTES[name], **row, **flags, passed=all(flags.values()),
                initial_changed=np.average(previous != data["E17"], weights=area),
                final_changed=np.average(old != first, weights=area)), zones


def identity(info, method, path, model):
    name = info["specimen"]
    archive, member = archived_source(name, method, "baseline")
    return dict(specimen=name, extractor=method, surface=info["surface"].replace(chr(92), "/"),
                surface_sha256=info["surface_sha256"], faces=info["faces"], segments=info["segments"],
                medial_archive=archive.as_posix(), medial_member=member, medial_sha256=digest(path),
                centres=len(model[0]), free_edges=len(model[2]), triangles=len(model[1]), sdf_sha256=info["sdf_sha256"])


def run_case(info, out):
    name = info["specimen"]
    method = ROUTES[name]
    surface, patches, previous = reference(info)
    path = archived_medial(name, method, out)
    model = load_ma(path)
    data = classify_input(surface, model, patches)
    np.savez_compressed(out / (name + ".npz"), **data)
    metrics, zones = measure(name, surface, model, data, previous)
    print(f"{name} ({method}): {metrics['regions']} final regions", flush=True)
    return identity(info, method, path, model), metrics, [dict(specimen=name, **z) for z in zones]


def provenance(cases):
    root = Path(__file__).parent
    sources = ("routed_run.py", "classification.py", "dimensional_regions.py", "run.py", "metrics.py", "protocol.json")
    return dict(cases=cases, source_sha256={f:digest(root/f) for f in sources},
                native_patch_archive_sha256=digest(BASE / "face-labels.zip"),
                python=platform.python_version(), packages={p:version(p) for p in ("numpy","scipy","vtk","trimesh")})


def run(out):
    records = {r["specimen"]:r for r in manifest()}
    out.mkdir(parents=True, exist_ok=False)
    measured = [run_case(records[name], out) for name in ROUTES]
    write_csv(out / "metrics.csv", [m for _, m, _ in measured])
    write_csv(out / "zones.csv", [z for _, _, zones in measured for z in zones])
    data = provenance([r for r, _, _ in measured])
    (out / "manifest.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    run(cli.parse_args().out)
