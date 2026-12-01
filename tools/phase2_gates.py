"""Local paired-feature tests and the predeclared Phase 2 acceptance gate."""
import argparse
from pathlib import Path

import numpy as np
from numba import njit
from scipy.spatial import cKDTree
from medial_volume import bounds, contains, power
from phase0 import load, write_json
from phase1_extract import signed_distance
from phase2_e07 import read_json
from phase2_scores import simplices
from phase2_suite import SPEC
from render import load_ma


def layer_samples(base, variant, count=4096):
    if not np.array_equal(base.faces,variant.faces):
        raise ValueError("Paired probe surfaces require matching face indices")
    rng = np.random.default_rng(SPEC["seed"])
    displacement = variant.triangles-base.triangles
    height = np.einsum("ij,ij->i",displacement.mean(axis=1),base.face_normals)
    weights = base.area_faces*np.maximum(0,height)
    faces = rng.choice(len(weights),count,p=weights/weights.sum())
    uv = rng.random((count,2))
    uv[uv.sum(axis=1)>1] = 1-uv[uv.sum(axis=1)>1]
    bary = np.column_stack((1-uv.sum(axis=1),uv))
    tris = base.triangles[faces] + rng.random((count,1,1))*displacement[faces]
    pts = np.einsum("ij,ijk->ik",bary,tris)
    return pts[(signed_distance(base)(pts)>0) & (signed_distance(variant)(pts)<0)]


@njit(cache=True)
def probe_cell(points, inside, simplex):
    a,b,c = simplex
    u,v = b-a,c-a
    uu,vv,uv = power(u,u),power(v,v),power(u,v)
    lower,upper = bounds(simplex,-1),bounds(simplex,1)
    for i in range(len(points)):
        if inside[i]:
            continue
        p = points[i]
        if lower[0]<=p[0]<=upper[0] and lower[1]<=p[1]<=upper[1] and lower[2]<=p[2]<=upper[2]:
            inside[i] = contains(p,a,u,v,uu,vv,uv)


@njit(cache=True)
def probe_all(points, balls, cells):
    inside = np.zeros(len(points),np.bool_)
    for ids in cells:
        probe_cell(points,inside,balls[ids])
    return inside


def memberships(path, query):
    model = load_ma(path)
    balls = np.column_stack((model[0],model[-1]))
    return probe_all(np.column_stack((query,np.zeros(len(query)))),balls,simplices(model))


def probe_axis(balls, query):
    inside = np.zeros(len(query),bool)
    for radius in np.unique(balls[:,3]):
        group = balls[balls[:,3]==radius,:3]
        ids = np.flatnonzero(~inside)
        inside[ids] = cKDTree(group).query(query[ids])[0] <= radius
    return inside


def observed(folder, label, query):
    if label=="E10":
        with np.load(folder/"scale-axes.npz") as data:
            balls = data["r144_s1.25"]
        return probe_axis(balls,query),balls[:,:3]
    if label=="E07":
        row = next(x for x in read_json(folder/"E07.json") if x["cutoff"]==.05)
        path = folder/row["file"]
    else:
        path = folder/("original.ma" if label=="original" else label+"-50.ma")
    return memberships(path,query),load_ma(path)[0]


def center_change(a, b, diagonal):
    if not len(a) or not len(b):
        return None
    distances = [cKDTree(q).query(p)[0] for p,q in ((a,b),(b,a))]
    return float(np.quantile(np.concatenate(distances),.95)/diagonal)


def contrasts(query, raw, a, b, centers):
    final, reverse = ~a & b, a & ~b
    groups = np.array_split(np.argsort(query[:,0]),3)
    retained = [float(final[g][raw[g]].mean()) if raw[g].any() else None for g in groups]
    return dict(probes=len(query), raw_positive=float(raw.mean()), final_positive=float(final.mean()),
                final_reverse=float(reverse.mean()), retained_by_x_third=retained, center_p95_diagonal=centers)


def pair_results(base, variant):
    one,two = (read_json(p/"record.json") for p in (base,variant))
    surfaces = [load(Path(r["reference"])) for r in (one,two)]
    query = layer_samples(*surfaces)
    if not len(query):
        raise ValueError("No probes in paired feature layer")
    raw = ~memberships(base/"original.ma",query) & memberships(variant/"original.ma",query)
    for label in ("E07","E08","E09","E10","E11","E12","E13"):
        (a,p),(b,q) = [observed(folder,label,query) for folder in (base,variant)]
        centers = center_change(p,q,np.linalg.norm(surfaces[0].extents))
        row = contrasts(query,raw,a,b,centers)
        yield dict(experiment=label,base_case=one["case"],variant_case=two["case"],**row)


def pair_pass(r):
    gate = SPEC["gate"]
    if r["raw_positive"] < gate["min_raw_positive_contrast_for_interpretable_test"]:
        return "insufficient input contrast"
    if r["variant_case"][2] == "ridge":
        retained = all(x is not None and x>=gate["min_retained_raw_ridge_contrast_per_longitudinal_third"] for x in r["retained_by_x_third"])
        return "pass" if retained and r["final_positive"]>=gate["min_ridge_positive_contrast"] else "fail"
    if r["variant_case"][2] == "bump_small":
        ok = r["final_positive"]<=gate["max_small_bump_positive_contrast"] and r["center_p95_diagonal"] is not None and r["center_p95_diagonal"]<=gate["max_small_bump_center_set_p95_diagonal"]
        return "pass" if ok else "fail"
    return "large-bump comparison"


def fidelity_gate(name, original, reduced, diagonal):
    g = SPEC["gate"]
    opening = reduced["projected_hole"]
    checks = dict(iou=original["iou"]-reduced["iou"]<=g["max_iou_drop"],
                  surface="p95" in reduced and "p95" in original and reduced["p95"]-original["p95"]<=diagonal*g["max_surface_p95_increase_diagonal"],
                  chord=reduced["chord_relative_error_p95"]-original["chord_relative_error_p95"]<=g["max_chord_relative_p95_increase"],
                  voxel_topology=reduced["solid_voxel_betti"]==reduced["reference_voxel_betti"])
    if name in ("ring","pelvis"):
        checks["opening"] = bool(opening and opening["reference_opening_covered"]>=g["minimum_opening_coverage"])
    return {key:bool(value) for key,value in checks.items()}


def baseline_gate(record):
    half = next(r for r in record["experiments"]["E13"] if r["retain"]==.5)
    name = record["case"][0]
    diag = np.linalg.norm(load(Path(record["reference"])).extents)
    tests = [fidelity_gate(name,a,b,diag) for a,b in zip(record["original"]["measurements"],half["measurements"])]
    ok = half["topology"]["betti_z2"] == [1,int(name in ("ring","pelvis")),0]
    hit = half["topology"]["vertices"] <= half["target"]
    return dict(target_reached=hit, topology=ok, grids=tests, passed=bool(hit and ok and all(all(c.values()) for c in tests)))


def paired_base(root, method, name):
    if name=="plate_control":
        return root/f"{name}-{method}-smooth"
    matched = root/f"{name}-{method}-matched"
    return matched if matched.is_dir() else root/f"{name}-{method}-baseline"


def evaluate_gates(root):
    pairs, base = [], {}
    for file in sorted(root.glob("*/record.json")):
        r = read_json(file)
        name,method,variant = r["case"]
        if variant == "baseline" and method=="mattopo":
            base[name] = baseline_gate(r)
        if variant in ("bump_small","bump_large","ridge"):
            for row in pair_results(paired_base(root,method,name),file.parent):
                pairs.append(dict(status=pair_pass(row),**row))
    return decision(base,pairs)


def decision(base, pairs):
    bumps = [p for p in pairs if p["experiment"]=="E13" and p["variant_case"][1:] == ["mattopo","bump_small"]]
    ridge, = [p for p in pairs if p["experiment"]=="E13" and p["variant_case"][1:] == ["mattopo","ridge"]]
    passed = len(base)==8 and all(b["passed"] for b in base.values()) and len(bumps)==8
    passed = passed and ridge["status"]=="pass" and all(p["status"]=="pass" for p in bumps)
    return dict(passed=passed,baselines=base,controls=pairs)


def require_complete(root):
    names = ("bent_plate","branch","curved_tube","femur","pelvis","rib","ring","scapula")
    expected = {(n,m,v) for n in names for m in ("cgal","mattopo") for v in ("baseline","bump_small","bump_large")}
    expected.update(("plate_control",m,v) for m in ("cgal","mattopo") for v in ("smooth","ridge"))
    expected.update((n,"mattopo","matched") for n in ("bent_plate","branch","curved_tube","pelvis","rib"))
    cases = [read_json(p) for p in root.glob("*/record.json")]
    if {tuple(r["case"]) for r in cases} != expected or len(cases)!=len(expected):
        raise ValueError("Incomplete Phase 2 inputs")
    for r in cases:
        half = next(x for x in r["experiments"]["E13"] if x["retain"]==SPEC["holdout_fraction"])
        if r["repeated_E13_sha256"]!=half["sha256"] or r["contraction_schedule"]!=SPEC["retained_fractions"]:
            raise ValueError(f"Replay or schedule mismatch for {r['case']}")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require_complete(args.run)
    write_json(args.output,evaluate_gates(args.run))
