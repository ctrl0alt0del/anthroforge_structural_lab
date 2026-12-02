"""Compact display geometry derived from the full precision replay files."""
import base64
import gzip
import json
from pathlib import Path

import numpy as np
from inputs import ROOT
from phase0 import load
from phase1_web.figures import camera


def array(values):
    a = np.asarray(values)
    if np.issubdtype(a.dtype,np.floating):
        a = np.round(a,6)
        if not np.isfinite(a).all():
            return np.where(np.isfinite(a),a,None).tolist()
    return a.tolist()


def sheet_data(out,chart):
    with np.load(out/(chart["geometry"]+".npz")) as f:
        data = {k:array(f[k]) for k in ("mid","faces","offsets","boundary")}
    methods = {}
    for k,score in chart["methods"].items():
        if "coordinates" in score:
            with np.load(out/(score["coordinates"]+".npz")) as v:
                methods[k] = {n:array(v[n]) for n in ("uv","edited_mid","edited_offsets")}
            methods[k].update(flips=score["flips"],collapsed=score["collapsed"],overlaps=score["overlaps"])
    return dict(data,methods=methods)


def path_data(out, path):
    if "geometry" not in path:
        return dict(error=path["error"])
    with np.load(out/(path["geometry"]+".npz")) as f:
        fields = {k:array(f[k]) for k in ("centers","axes","s","contours","measures")}
    return dict(fields,closed=path["closed"],missing=path["missing"],wrong=path["wrong_region_stations"])


def region_data(out,r):
    result = dict(id=r["region"],dim=r["dimension"],area=r["area"],screen=r["screen"])
    if r["dimension"]==2:
        ordered = sorted(r["charts"],key=lambda c:-c["faces"])
        return dict(result,pieces=[sheet_data(out,c) for c in ordered],coverage=r["facing_coverage"])
    if r["dimension"]==1:
        paths = sorted(r["paths"],key=lambda p:-p.get("length",0))
        result.update(pieces=[path_data(out,p) for p in paths],cross=r["solid_crossings"],coverage=r["source_coverage"])
        if "trunk" in r:
            result["trunk"] = region_data(out/"trunks",r["trunk"])
        return result
    with np.load(out/(r["geometry"]+".npz")) as f:
        compact = {k:array(f[k]) for k in ("center","axes","eigenvalues","local","faces")}
    return dict(result,pieces=[compact],ambiguous=r["ambiguous"])


def display_case(case,out):
    source = load(ROOT/case["reference_surface"].replace(chr(92),"/"))
    axes,_,_ = camera(source,"oblique")
    return dict(vertices=array(source.vertices),faces=array(source.faces),axes=array(axes),
                regions=[region_data(out,r) for r in case["regions"]])


def atlas(results,out,destination):
    cases = {c["specimen"]:display_case(c,out) for c in results}
    data = json.dumps(cases,allow_nan=False,separators=(",",":")).encode()
    encoded = base64.b64encode(gzip.compress(data,mtime=0)).decode()
    root = Path(__file__).parent
    template = (root/"atlas.html").read_text(encoding="utf8")
    script = (root/"atlas.js").read_text(encoding="utf8")
    destination.write_bytes(template.replace("/*SCRIPT*/",script).replace("/*DATA*/",encoded).encode())
