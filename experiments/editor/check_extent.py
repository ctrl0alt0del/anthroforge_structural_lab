"""Reproduce adjustable feature selection on the Phase 2 control meshes and scapula."""
import argparse
import json
from pathlib import Path

import numpy as np

from check_acromion import region_measurement, review_regions
from model import load, specimen
from part_edit import extended_cut, relief_edit
from pruning import reference
from selection_control import Settings, resolve


def ridge_result():
    case = specimen("ridge")
    smooth = load(case.path.with_name("smooth.obj"))
    cfg = Settings("relief",25,.5)
    patch = resolve("ridge",18,cfg)
    checks = [np.array_equal(patch.faces,resolve("ridge",i,cfg).faces) for i in (2351,1679,2423)]
    target,stats = relief_edit("ridge",18,cfg)
    lift = np.linalg.norm(case.surface.vertices-smooth.vertices,axis=1)
    recall = np.mean(patch.vertices[lift>.12*lift.max()])
    return dict(reach_percent=cfg.reach,fit_radius_percent=cfg.scale,crest_clicks=[18,2351,1679,2423],identical_selections=all(checks),faces=int(patch.faces.sum()),
                recall_above_12pct_peak=float(recall),outside_vertex_drift=float(np.max(np.abs(target.vertices[~patch.vertices]-case.surface.vertices[~patch.vertices]))),
                volume_removed_over_added=float((case.surface.volume-target.volume)/(case.surface.volume-smooth.volume)),**stats)


def scapula_result(clavicle, humerus):
    case = specimen("scapula")
    cfg = Settings("part",25,8)
    start = resolve("scapula",2725,Settings("part",25,0))
    patch = resolve("scapula",2725,cfg)
    same = np.array_equal(patch.faces,resolve("scapula",19065,cfg).faces)
    _,new,stats = extended_cut("scapula",2725,cfg)
    (origin,pitch,_),original = reference("scapula")
    xyz = origin+np.argwhere(original)*pitch
    regions,scale = review_regions(case,clavicle,humerus)
    checks = {k:region_measurement(case.surface,r,patch.vertices,xyz,~new[original],4*scale) for k,r in regions.items()}
    return dict(original_faces=int(start.faces.sum()),extended_faces=int(patch.faces.sum()),extended_area=float(case.surface.area_faces[patch.faces].sum()/case.surface.area),
                root_click=19065,root_inside_original=bool(start.vertices[19065]),root_click_matches=same,stats=stats,probes=checks)


def small_detail_result():
    case = specimen("femur_bump")
    smooth = load(case.path.with_name("baseline.obj"))
    lift = np.linalg.norm(case.surface.vertices-smooth.vertices,axis=1)
    truth = lift>.12*lift.max()
    cfg = Settings("relief",6,0)
    patch = resolve("femur_bump",661,cfg)
    result = dict(source_area=float(case.surface.area_faces[patch.faces].sum()/case.surface.area),
                  recall_above_12pct_peak=float(patch.vertices[truth].mean()),selected_vertices=int(patch.vertices.sum()))
    try:
        relief_edit("femur_bump",661,cfg)
        return dict(result,cap_passed=True)
    except ValueError as exc:
        return dict(result,cap_passed=False,reason=str(exc))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("clavicle","humerus","output"):
        cli.add_argument(name,type=Path)
    args = cli.parse_args()
    result = dict(scapula=scapula_result(args.clavicle,args.humerus),ridge=ridge_result(),femur_bump=small_detail_result())
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf8")
