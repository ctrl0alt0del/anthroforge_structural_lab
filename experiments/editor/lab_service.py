"""Loopback workspace assets and validated structural operations."""
import json
from pathlib import Path

import numpy as np
from lab_coordinates import coordinates
from lab_data import BONES, ROOT, export_reduction, extraction, medial, reduced, represented, source, study, triangles
from lab_feature import changed, criteria, describe, patch_obj
from lab_tools import bindings, tool_recipe
from lab_validation import check_displayed
from lab_sheet import check_resolution, sheet_view, export_sheet
from lab_primitives import catalogue as fits, preview as fit_preview, exported as fit_export

HERE = Path(__file__).resolve().parent
FILES = ("index.html","studio.css","studio.js","scene.js","layers.js","feature.js","phase4.js","studies.js","state.js","stations.js","project.js","sheet.js","fits.js")
ASSETS = {"/studio/"+f:HERE/"studio"/f for f in FILES}
REPORTS = {"extraction":"phase1-report","classification":"phase3-results","simplification":"structural-simplification",
           "coordinates":"phase4-results","transfer":"phase4-transfer","unguided":"phase2-results","pilot":"guided-pilot"}
ASSETS.update({"/studies/"+v+".html":ROOT/"docs"/(v+".html") for v in REPORTS.values()})
SHEET_REPORT = "/studies/current-sheet.html"
ASSETS[SHEET_REPORT] = ROOT/"docs/current-sheet.html"
ASSETS["/studies/phase5-results.html"] = ROOT/"docs/phase5-results.html"
ASSETS["/studies/phase3-1.html"] = ROOT/"docs/phase3-1.html"
ASSETS["/studies/sheet-enclosure.html"] = ROOT/"docs/sheet-enclosure.html"
ASSETS["/studies/rim-network.html"] = ROOT/"docs/rim-network.html"
ASSETS["/studies/detail-cleanup.html"] = ROOT/"docs/detail-cleanup.html"
ASSETS["/studies/seam-relax.html"] = ROOT/"docs/seam-relax.html"
for filename in ("manifest.json","matrix.csv","geometry.zip","enclosure.json","enclosure.zip","rim-network.zip","rim-network.json",
                 "detail-cleanup.zip","detail-cleanup.json","turn-fit.zip","turn-fit.json","bump-fit.zip","bump-fit.json",
                 "seam-relax.zip","seam-relax.json","current-sheet.zip","current-sheet.json"):
    ASSETS["/benchmarks/phase3-1/"+filename] = ROOT/"benchmarks/phase3-1"/filename
TRIAL = ROOT/"runs/phase1-web-site/dist/guided-input"
ASSETS.update({"/guided-input/"+n:TRIAL/n for n in ("index.json","index.html","trial.js",
               *(name+".json" for name in (*BONES,"bent_plate","branch","curved_tube","ring","plate_control")))})
ASSETS["/guided-input/"] = TRIAL/"index.html"


def choice(data,key,allowed):
    value = data[key]
    if value not in allowed:
        raise ValueError("Unsupported "+key+".")
    return value


def sweep(data):
    return data["case"],choice(data,"arm",("regions","patches")),data["method"],str(data["setting"])


def shape(data):
    if data.get("solid"):
        surface = represented(*sweep(data))
        return triangles(surface.vertices,surface.faces)
    return medial(reduced(*sweep(data))[1])


def feature_args(data):
    return criteria(data["case"],data["feature"])


def sheet_args(data):
    return data["case"],check_resolution(data["tolerance"]),feature_args(data) if data.get("feature") else None


def edit_geometry(data):
    surface,native,stats = changed(*feature_args(data))
    return dict(geometry=triangles(surface.vertices,surface.faces),native=native is not None,
                removed=float(stats["fraction"]),centres=int(stats.get("removed",0)))


def local_coordinates(data):
    name = data["case"]
    use = choice(data,"input",("original","reduced","edit","tool","sheet"))
    if use=="sheet":
        _,level,feature = sheet_args(data)
        args = name,"patches","sheet",level,use,feature
    else:
        feature = tool_recipe(name,data["tool"]) if use=="tool" else feature_args(data) if use=="edit" else None
        args = (*sweep(data),use,feature)
    rid = data["region"]
    if type(rid)!=int or rid not in np.unique(study(name)[3]["region"]):
        raise ValueError("Unknown source region.")
    return coordinates(args,rid,choice(data,"policy",("branches","diameter")),data["chart"],
                       choice(data,"solver",("uniform","harmonic","spectral")))


def download(data):
    item = choice(data,"item",("selection","edit-obj","edit-ma","reduction","sheet"))
    if item=="sheet":
        return "application/zip",export_sheet(*sheet_args(data))
    if item=="reduction":
        return "application/octet-stream",export_reduction(*sweep(data))
    if item=="selection":
        return "text/plain",patch_obj(feature_args(data))
    surface,native,_ = changed(*feature_args(data))
    if item=="edit-obj":
        return "text/plain",surface.export(file_type="obj").encode()
    if native is None:
        raise ValueError("A relief edit exports as an OBJ surface.")
    return "application/octet-stream",native


def studio_api(route,data):
    name = choice(data,"case",BONES)
    handlers = {"source":lambda:dict(source(name),sheet_report=SHEET_REPORT),"bindings":lambda:bindings(name),"extract":lambda:medial(extraction(name,data["route"])),
                "model":lambda:shape(data),"sheet":lambda:sheet_view(*sheet_args(data),solid=data.get("solid",False)),"pick":lambda:describe(feature_args(data)),
                "preview":lambda:edit_geometry(data),"coordinates":lambda:local_coordinates(data),
                "check":lambda:check_displayed(local_coordinates(data),data["controls"]),
                "fits":lambda:fits(data),"fit-preview":lambda:fit_preview(data),"fit-export":lambda:fit_export(data)}
    action = route.removeprefix("/api/lab/")
    if action=="download":
        return download(data)
    if action not in handlers:
        raise ValueError("Unknown workspace operation.")
    body = handlers[action]()
    return "application/json",json.dumps(body,separators=(",",":"),allow_nan=False).encode()
