"""Build the offline Phase 3 atlas from the published inputs and results."""
import argparse
import base64
import csv
import io
import json
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, Path as Member

import numpy as np
from PIL import Image
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from atlas_images import candidates, face_view, loss_images, patch_lines, scene, solid_images
from boundary_inputs import ROOT, ROUTES
from inventory import hash_file
from phase0 import load
from render import load_ma

HERE = Path(__file__).parent


def table(path):
    with path.open(encoding="utf8",newline="") as stream:
        return list(csv.DictReader(stream))


def original_model(info):
    with ZipFile(ROOT/info["medial_archive"]) as source:
        if sha256(source.read(info["medial_member"])).hexdigest()!=info["medial_sha256"]:
            raise ValueError("Original structure changed")
        return load_ma(Member(source,info["medial_member"]))


def models_for(rows, package, info):
    models = {"original":original_model(info)}
    for key,r in rows.items():
        models[key] = load_ma(Member(package,r["sha256"]+".ma"))
    return models


def surfaces(result, name, surface, aux, state):
    lookup = face_view(surface,state)
    with np.load(io.BytesIO(aux.read(name+"/source.npz"))) as fields:
        result["lines"] = patch_lines(lookup,fields["segments"])
    with np.load(io.BytesIO(aux.read(name+"/probe-loss.npz"))) as maps:
        result["loss"] = loss_images(surface,lookup,state[2],maps)
    if name == "scapula":
        with np.load(io.BytesIO(aux.read(name+"/acromion.npz"))) as masks:
            result["candidates"] = candidates(surface,lookup,state[2],masks)


def payload(name, case, rows, geo, aux):
    info = case["input"]
    expected = {key:float(r["iou"]) for key,r in rows.items()}
    expected["original"] = case["original"]["grids"][-1]["iou"]
    if hash_file(ROOT/info["surface"])[0] != info["surface_sha256"]:
        raise ValueError("Changed source surface")
    surface = load(ROOT/info["surface"])
    result = dict(extractor=info["extractor"],patches=info["segments"],rows=rows,original=expected["original"])
    with scene(surface,name) as state:
        surfaces(result,name,surface,aux,state)
        result["solid"],result["deltas"] = solid_images(surface,models_for(rows,geo,info),state,expected)
    return result


def pack(base):
    meta = json.loads((base/"manifest.json").read_text())
    for file,sha in meta["files_sha256"].items():
        if hash_file(base/file)[0]!=sha: raise ValueError(f"Changed study file: {file}")
    sweep = [r for r in table(base/"sweep.csv") if r["primary"]=="True" and r["resolution"]=="216"]
    cases = {}
    with ZipFile(base/"geometry.zip") as geo, ZipFile(base/"source-fields.zip") as aux:
        for name in ROUTES:
            rows = {r["arm"]+"_"+r["method"]:r for r in sweep if r["specimen"]==name}
            cases[name] = payload(name,meta["cases"][name],rows,geo,aux)
    local = [r for r in table(base/"patch-loss.csv") if r["selection"] in ("acromion","other")]
    return dict(cases=cases,acromion=table(base/"acromion.csv"),local=local)


def feature_figure(data, out):
    case = data["cases"]["scapula"]
    fig = Figure(figsize=(12,3.9),facecolor="#f8f8f2")
    FigureCanvasAgg(fig)
    labels = [("reference","Editor reference"),("seed_patch","Clicked patch"),("neck_union","Two-patch candidate")]
    lines = Image.open(io.BytesIO(base64.b64decode(case["lines"])))
    for axis,(key,title) in zip(fig.subplots(1,3),labels):
        image = Image.open(io.BytesIO(base64.b64decode(case["candidates"][key]))).convert("RGBA")
        image.alpha_composite(lines)
        axis.imshow(image)
        axis.set_title(title,color="#183b32",fontsize=14)
        axis.axis("off")
    fig.text(.5,.035,"Teal · match        Amber · missed reference area        Purple · extra selected area",ha="center")
    fig.subplots_adjust(left=.01,right=.99,bottom=.09,top=.91,wspace=.015)
    fig.savefig(out,dpi=135)


def build(base, out, figure=None):
    data = pack(base)
    if figure is not None:
        feature_figure(data,figure)
    template = (HERE/"atlas.html").read_text(encoding="utf8")
    page = template.replace("/*DATA*/",json.dumps(data,separators=(",",":")))
    out.write_bytes(page.encode())


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("benchmark",type=Path)
    cli.add_argument("html",type=Path)
    cli.add_argument("--figure",type=Path)
    args = cli.parse_args()
    build(args.benchmark,args.html,args.figure)
