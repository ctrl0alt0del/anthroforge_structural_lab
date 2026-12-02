"""Measure original and reduced solids on a common pair of lattices per bone."""
import io
import json
import subprocess
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from boundary_inputs import CURRENT, ROOT, manifest
from intersections import intersection_report
from inventory import hash_file
from medial_volume import reference_mask, voxelize
from phase0 import load, mesh
from phase1_fidelity import grid, measure
from phase1_web.figures import principal_axes
from render import load_ma


def experiment(folder):
    record = json.loads((folder/"experiment.json").read_text())
    info = record["input"]
    if record["phase2_sha256"] != hash_file(CURRENT/"face-labels.zip")[0]:
        raise ValueError("Changed Phase 2 results")
    path = ROOT/info["surface"]
    if hash_file(path)[0] != info["surface_sha256"] or hash_file(folder/"original.ma")[0] != info["medial_sha256"]:
        raise ValueError("Input geometry changed")
    with ZipFile(CURRENT/"face-labels.zip") as archive:
        with np.load(io.BytesIO(archive.read(info["specimen"]+".npz"))) as saved:
            fields = {k:saved[k] for k in ("centre_index","segments","dimension","region")}
    return load(path), record, fields


def frames(surface, model, folder, record):
    basis = principal_axes(surface)
    rotated = mesh(surface.vertices@basis,surface.faces)
    bounds = [np.column_stack((model[0]@basis,model[-1]))]
    for row in record["arms"]["regions"]:
        if row["method"]=="E10":
            points,_,_,_,radius = load_ma(folder/"regions"/row["file"])
            bounds.append(np.column_stack((points@basis,radius)))
    spheres = np.vstack(bounds)
    return [(r,basis,rotated,*grid(rotated,spheres,r)) for r in (144,216)]


def occupancy(model, frame):
    _,basis,_,origin,pitch,shape = frame
    points,faces,edges,isolated,radii = model
    balls = np.column_stack((points@basis-origin,radii))/pitch
    return voxelize(shape,balls,faces,edges,isolated)


def sample_locations(surface, model, owners, frame):
    _,basis,_,origin,pitch,shape = frame
    start = surface.triangles_center
    offset = model[0][owners]-start
    points = start[:,None,:]+np.array([.125,.25,.5])[None,:,None]*offset[:,None,:]
    coords = np.rint((points@basis-origin)/pitch).astype(int)
    if np.any(coords<0) or np.any(coords>=shape):
        raise ValueError("Material probe outside common grid")
    return tuple(coords.transpose(2,0,1))


def structure(path, model, method):
    points,faces,_,_,_ = model
    exe = ROOT/"build/Release/aflab_homology.exe"
    abstract = None if method=="E10" else json.loads(subprocess.check_output([str(exe),str(path)]))["betti_z2"]
    crossings = intersection_report(mesh(points,faces))["pair_count"] if len(faces) else 0
    return dict(centres=len(points),triangles=len(faces),crossings=crossings,abstract_betti=abstract)


def inspect_grid(model, frame):
    resolution,_,surface,origin,pitch,_ = frame
    mask = occupancy(model,frame)
    score = measure(surface,mask,origin,pitch)
    hole = score["projected_hole"]
    return mask, dict(resolution=resolution,iou=score["iou"],p95=score["p95"],chord=score["chord_relative_error_p95"],
                      opening=hole["reference_opening_covered"] if hole else None,betti=score["solid_voxel_betti"],
                      reference_betti=score["reference_voxel_betti"])


def inspect_file(path, method, lattices, coords, eligible):
    model = load_ma(path)
    checks = []
    for frame in lattices:
        mask,score = inspect_grid(model,frame)
        checks.append(score)
    lost = (eligible & ~mask[coords]).sum(axis=1).astype(np.uint8)
    return dict(**structure(path,model,method),grids=checks), lost


def eligible_probes(surface, original, fields, frame):
    coords = sample_locations(surface,original,fields["centre_index"],frame)
    _,_,rotated,origin,pitch,shape = frame
    raw = occupancy(original,frame)
    real = reference_mask(rotated,origin,pitch,shape)
    return coords,(raw & real)[coords]
