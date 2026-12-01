"""Replay the one-click trial. Supply matching BodyParts3D right clavicle and humerus STLs."""
import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import trimesh
from scipy.spatial import cKDTree

from features import connected_region
from model import specimen
from part_edit import edit, source_hash
from pruning import reference
from surface_parts import parts, pick, surface_network

SCAPULA = "c11f4d9cefa775be6962e8c8354ce80d45c9e7e5b332f8b2e290571eeeeab6d3"
CLAVICLE = "f340050375ea4397a85082fb7bd68ea553d52f4718656599804ecf8f4c7768be"
HUMERUS = "6e26ad2b9794b136000abe2cc0b54cade989b943214e2149732cc2db2e337dce"
CLICKS = [10211,2725,2686,4811]
GUARDS = {"coracoid_tip":22009,"medial_spine":46811,"inferior_blade":43496}


def neighbor_distances(path, digest, transform, vertices):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError("Neighbor mesh fingerprint mismatch.")
    points = trimesh.load_mesh(path).vertices
    return cKDTree(points@transform[:3,:3].T+transform[:3,3]).query(vertices)[0]


def review_regions(case, clavicle, humerus):
    vertices = case.surface.vertices
    transform = np.array(json.loads(case.path.with_suffix(".json").read_text())["transform_original_to_variant"])
    scale = transform[0,0]
    clav = neighbor_distances(clavicle,CLAVICLE,transform,vertices)
    hum = neighbor_distances(humerus,HUMERUS,transform,vertices)
    regions = {name:np.linalg.norm(vertices-vertices[i],axis=1)<4*scale for name,i in GUARDS.items()}
    regions.update(clavicular_contact=clav<clav.min()+.012,humeral_contact=hum<3*scale)
    return regions,scale


def overlap_reference(surface, selected):
    # Rough investigator-defined spine/acromion transition. Evaluation only.
    side = (surface.vertices-[-.13,.05,.25])@[-.65,-.6,.48]>0
    ids = connected_region(surface_network(surface),side,CLICKS[0])
    region = np.zeros_like(selected)
    region[ids] = True
    return float((selected&region).sum()/(selected|region).sum())


def region_measurement(surface, region, selected, xyz, lost, distance):
    near = cKDTree(surface.vertices[region]).query(xyz)[0]<distance
    return dict(source_vertices=int(region.sum()),selected_vertices=int((selected&region).sum()),
                original_voxels_within_4mm=int(near.sum()),removed_voxels_within_4mm=int((near&lost).sum()))


def removal_measurements(case, index, regions, scale, selected):
    native,new,metrics = edit("scapula",index)
    (origin,pitch,_),original = reference("scapula")
    occ = np.argwhere(original)
    xyz = origin+occ*pitch
    lost = ~new[original]
    probes = {n:region_measurement(case.surface,r,selected,xyz,lost,4*scale) for n,r in regions.items()}
    return dict(metrics=metrics,native_sha256=hashlib.sha256(native).hexdigest(),probes=probes)


def audit(clavicle, humerus):
    case = specimen("scapula")
    if source_hash("scapula")!=SCAPULA:
        raise ValueError("Source surface fingerprint mismatch.")
    regions,scale = review_regions(case,clavicle,humerus)
    ids = [pick("scapula",i) for i in CLICKS]
    if len(set(ids))!=1:
        raise ValueError("Clicks selected different surface regions.")
    _,selected,faces = parts("scapula")[ids[0]]
    result = removal_measurements(case,ids[0],regions,scale,selected)
    return dict(source_sha256=SCAPULA,clavicle_sha256=CLAVICLE,humerus_sha256=HUMERUS,click_vertices=CLICKS,
                selected_faces=int(faces.sum()),area_fraction=float(case.surface.area_faces[faces].sum()/case.surface.area),
                approximate_reference_vertex_iou=overlap_reference(case.surface,selected),**result)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("clavicle","humerus","output"):
        cli.add_argument(name,type=Path)
    args = cli.parse_args()
    start = perf_counter()
    result = audit(args.clavicle,args.humerus)
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf8")
    print(f"Four clicks checked in {perf_counter()-start:.2f} seconds.")
