"""Check geometry shared by all charts of a region and evaluate the declared screen."""
import numpy as np
from inputs import crossed, p95
from charts import parameterize, quality
from sheets import envelope
from phase0 import mesh, samples
from phase1_extract import signed_distance
from checks import analytic_guide


def collected(out, charts, method=None):
    ids, faces, positions, offsets = [],[],[],[]
    for c in charts:
        with np.load(out/(c["geometry"]+".npz")) as g:
            labels = g["source_vertices"]
            ids.append(labels)
            faces.append(labels[g["faces"]])
            if method is None:
                positions.append(g["mid"])
                offsets.append(g["offsets"])
            else:
                with np.load(out/(c["methods"][method]["coordinates"]+".npz")) as u:
                    positions.append(u["edited_mid"])
                    offsets.append(u["edited_offsets"])
    return np.concatenate(ids), np.vstack(faces), np.vstack(positions), np.vstack(offsets)


def stitched(arrays):
    ids,f,p,h = arrays
    vertices,first,inverse = np.unique(ids,return_index=True,return_inverse=True)
    gap = np.linalg.norm(p-p[first][inverse],axis=1)+np.linalg.norm(h-h[first][inverse],axis=1)
    return p[first],np.searchsorted(vertices,f),h[first],float(gap.max())


def combined_crossings(mid, faces, delta):
    xyz, shell = envelope(mid,faces,delta)
    return dict(middle_crossings=crossed(mid,faces),solid_crossings=crossed(xyz,shell))


def sheet_method(out, r, method, nominal):
    charts = r["charts"]
    scores = [c["methods"][method] for c in charts]
    if not scores or any("error" in s for s in scores):
        return dict(passed=False,reason="missing UV chart")
    mid,f,h,gap = stitched(collected(out,charts,method))
    folds = sum(s["flips"]+s["collapsed"] for s in scores)
    overlaps = sum(s["overlaps"] for s in scores)
    cross = combined_crossings(mid,f,h)["solid_crossings"]
    stable = r["stability"].get("uv_error",{}).get(method)
    displacement = np.linalg.norm(mid-nominal[0],axis=1).max()
    ok = (r["physical_ok"] and not (folds or overlaps or cross) and gap<1e-7 and
          displacement>1e-9 and stable is not None and stable<.001)
    return dict(passed=bool(ok),folds=folds,uv_overlaps=overlaps,edited_crossings=cross,seam_gap=gap,
                max_bend=float(displacement),rigid_uv_error=stable)


def generator_check(r, nominal):
    recorded = analytic_guide(r["specimen"])
    if recorded is None or not len(recorded[1]):
        return {}
    p,f,_ = recorded
    mid,faces,_,_ = nominal
    truth, actual = mesh(p,f),mesh(mid,faces)
    random = np.random.default_rng(20261202)
    return dict(to_guide_p95=p95(abs(signed_distance(truth)(samples(actual,4096,random)))),
                from_guide_p95=p95(abs(signed_distance(actual)(samples(truth,4096,random)))))


def sheet_screen(r,out):
    charts = r["charts"]
    if not charts:
        return dict(passed=False,methods={},reason="No supported material sheet")
    nominal = stitched(collected(out,charts))
    total = combined_crossings(*nominal[:3])
    exterior = sum(c["outside_middle_samples"] for c in charts)
    stable = r["stability"].get("same_charts") and r["stability"]["mid_error"]<1e-6
    r["physical_ok"] = bool(r["facing_coverage"]>=.8 and not exterior and not any(total.values()) and stable)
    methods = {m:sheet_method(out,r,m,nominal) for m in ("harmonic","uniform","spectral")}
    return dict(passed=methods["uniform"]["passed"],methods=methods,**total,outside_middle_samples=exterior,
                reference=generator_check(r,nominal),seam_gap=nominal[3])


def curve_screen(r):
    good = [p for p in r["paths"] if "geometry" in p]
    faults = sum(p["missing"]+p["outside"]+p["outside_guide"]+p["wrong_region_stations"] for p in good)
    stable = r["stability"]
    frames = stable.get("same_paths") and stable["path_error"]<1e-6 and stable["frame_error"]<1e-6
    seam_ok = all(not p["closed"] or p["seam_frame_error"]<1e-6 for p in good)
    solids = r["solid_crossings"] == 0 and r["edited_crossings"] == 0
    supported = r["source_coverage"]>=.8 and len(good)==len(r["paths"])
    return dict(passed=bool(frames and good and not faults and solids and seam_ok and supported),
                complete_paths=len(good),station_faults=faults,stations=sum(p["stations"] for p in good))


def compact_screen(r):
    s = r["stability"]
    ok = s["center_error"]<1e-6 and s["eigen_error"]<1e-6 and r["center_distance"]<0 and r["edited_crossings"]==0
    return dict(passed=bool(ok),unique_axes=bool(ok and not r["ambiguous"] and min(s["axis_cosines"])>.999))


def calibrate():
    p,f,_ = analytic_guide("bent_plate")
    return {m:quality(p,f,parameterize(p,f,m)) for m in ("uniform","harmonic","spectral")}


def screen(r,out):
    if r["dimension"] == 2:
        return sheet_screen(r,out)
    return curve_screen(r) if r["dimension"] == 1 else compact_screen(r)
