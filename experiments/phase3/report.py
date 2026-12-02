"""Publish the tested face labels, region measurements and a self-contained atlas."""
import argparse
import base64
import csv
import io
import json
import shutil
import zipfile
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from PIL import Image

from classification import SPEC
from guide_figure import guide_figure
from metrics import NAMES, regions
from phase0 import load
from run import CASES, METHODS, digest, write_csv
from views import specimen_views
from dimensional_regions import CURRENT
from routed_views import comparison_figure, current_layers

DISPLAY = {"pelvis":"Hip bone","branch":"Branching tube","bulb_sweep":"Bulb and stem"}


def title(key):
    return DISPLAY.get(key,key.replace("_"," ").capitalize())


def read_rows(path):
    with path.open(encoding="utf8") as file:
        return list(csv.DictReader(file))


def region_rows(name, method, surface, labels, diameter):
    ids, area = regions(surface, labels)
    a, b = ids[surface.face_adjacency].T
    pairs = np.unique(np.sort(np.column_stack((a[a != b],b[a != b])),axis=1),axis=0)
    for i, fraction in enumerate(area):
        use = ids == i
        xyz = surface.vertices[surface.faces[use]].reshape(-1,3)
        neighbors = np.unique(pairs[np.any(pairs == i,axis=1)])
        dim = labels[np.flatnonzero(use)[0]]
        yield dict(specimen=name,method=method,region=i,dimension=int(dim),label=NAMES[dim] if dim >= 0 else "unresolved",
                   area_fraction=fraction,extent_diagonal=np.linalg.norm(np.ptp(xyz,axis=0))/np.linalg.norm(surface.extents),
                   mean_medial_diameter=np.average(diameter[use],weights=surface.area_faces[use]),
                   adjacent_regions=" ".join(map(str,neighbors[neighbors != i])))


def verify_repeat(first, second):
    rows = {}
    for case in CASES:
        with np.load(first/(case+".npz")) as a, np.load(second/(case+".npz")) as b:
            if set(a.files) != set(b.files) or not all(np.array_equal(a[k],b[k],equal_nan=True) for k in a.files):
                raise ValueError("Repeat mismatch: " + case)
        rows[case] = digest(first/(case+".npz"))
    for name in ("metrics.csv","zones.csv"):
        if (first/name).read_bytes() != (second/name).read_bytes():
            raise ValueError("Repeat mismatch: " + name)
    return rows


def historical_summary(surface, fields):
    idx = fields["scales"][fields["centre_index"]]
    share = [float(np.average(idx == i, weights=surface.area_faces)) for i in range(3)]
    raw, _ = regions(surface, fields["E19_unregularized"])
    return dict(scale_area=share, before_regions=int(raw.max()+1))


def case_payload(info, run, metrics, zones, current):
    from render import load_ma
    name = info["specimen"]
    surface = load(Path(info["surface"]))
    with np.load(run/(name+".npz")) as fields:
        diameter = 2 * load_ma(Path(info["medial"]))[-1][fields["centre_index"]] / np.linalg.norm(surface.extents)
        rows = [row for m in METHODS for row in region_rows(name,m,surface,fields[m],diameter)]
        result = dict(title=title(name), **specimen_views(name,surface,fields), native=info["segments"])
        result.update(historical_summary(surface,fields))
        result["metrics"] = {r["method"]:r for r in metrics if r["specimen"] == name}
        result["zones"] = [r for r in zones if r["specimen"] == name]
        current_layers(info,surface,fields,result,current)
    return result, rows


def atlas_data(args, cases):
    metrics = read_rows(args.run/"metrics.csv")
    zones = read_rows(args.run/"zones.csv")
    data, rows = {}, []
    for case in cases:
        result, regions_for_case = case_payload(case,args.run,metrics,zones,args.current)
        data[case["specimen"]] = result
        rows.extend(regions_for_case)
    write_csv(args.out/"regions.csv",rows)
    return data


def contact_sheet(data, out):
    fig = Figure(figsize=(12,5.8),facecolor="#f8f8f2")
    FigureCanvasAgg(fig)
    for ax, name in zip(fig.subplots(2,4).flat, ("rib","femur","scapula","pelvis","curved_tube","branch","bent_plate","ring")):
        case = data[name]
        image = Image.open(io.BytesIO(base64.b64decode(case["views"]["E19"][0])))
        ax.imshow(image)
        ax.axis("off")
        ax.set_title(case["title"],fontsize=13,color="#193d34")
    fig.subplots_adjust(left=.01,right=.99,bottom=.075,top=.93,wspace=.02,hspace=.12)
    fig.text(.5,.023,"Purple   compact       •       Orange   sweep       •       Teal   plate",
             ha="center",color="#163c34",fontsize=12)
    fig.savefig(out/"classified.png",dpi=140)


def package(args, hashes):
    manifest = json.loads((args.run/"manifest.json").read_text())
    manifest.update(arrays_sha256=hashes, repeat="All saved arrays and both metric tables matched across two complete runs.")
    with zipfile.ZipFile(args.out/"face-labels.zip","w",zipfile.ZIP_DEFLATED) as archive:
        for key in CASES:
            archive.write(args.run/(key+".npz"), key+".npz")
        for path in sorted(args.mid.glob("*-mid.npz")):
            archive.write(path,path.name)
    manifest["archive_sha256"] = digest(args.out/"face-labels.zip")
    (args.out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf8")
    for path in (args.run/"metrics.csv",args.run/"zones.csv",args.mid/"midsurface.json"):
        shutil.copyfile(path,args.out/path.name)
    return manifest["cases"]


def atlas_html(data, guide):
    template = Path(__file__).with_name("atlas.html").read_text(encoding="utf8")
    script = Path(__file__).with_name("region_inspector.js").read_text(encoding="utf8")
    text = template.replace("/*REGION_INSPECTOR*/",script)
    text = text.replace("/*GUIDE_IMAGE*/",base64.b64encode(guide.read_bytes()).decode("ascii"))
    return text.replace("/*PHASE3_DATA*/",json.dumps(data,separators=(",",":")))


def publish(args):
    hashes = verify_repeat(args.run,args.repeat)
    args.out.mkdir(parents=True,exist_ok=False)
    cases = package(args,hashes)
    data = atlas_data(args,cases)
    contact_sheet(data,args.out)
    comparison_figure(data,args.out/"anatomical-dimensions.png")
    guide = args.out / "primitive-guides.png"
    guide_figure(cases,guide)
    html = args.html or args.out / "atlas.html"
    html.write_bytes(atlas_html(data,guide).encode("utf8"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("run","repeat","mid","out"):
        cli.add_argument(key,type=Path)
    cli.add_argument("--html", type=Path)
    cli.add_argument("--current", type=Path, default=CURRENT, help="Verified four-bone Phase 2 directory")
    publish(cli.parse_args())
