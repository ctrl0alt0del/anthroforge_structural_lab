"""Render current Phase 2 layers alongside the original six-method comparison."""
import base64
import io
from zipfile import ZipFile

import numpy as np
from PIL import Image
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from dimensional_regions import ROUTES, manifest, voted
from metrics import zone_results
from region_views import region_index, visible_regions
from views import DIM, colored_view, encoded, projections


def border_overlay(image, lookup, patches):
    pixels = np.where(lookup >= 0, patches[lookup], -1)
    borders = np.zeros(lookup.shape, bool)
    for axis in (0, 1):
        moved = np.moveaxis(pixels, axis, 0)
        edge = (moved[1:] != moved[:-1]) & (moved[1:] >= 0) & (moved[:-1] >= 0)
        np.moveaxis(borders, axis, 0)[1:] |= edge
    colors = np.asarray(image).copy()
    colors[borders] = [47, 64, 65]
    return Image.fromarray(colors)


def populate_views(surface, fields, patches, result):
    ids, records = region_index(surface, fields)
    result["regions"].update(records)
    for key in fields:
        result["pick"][key], result["views"][key] = [], []
    for lookup, axes in projections(surface):
        for key, labels in fields.items():
            picture = colored_view(surface, lookup, axes, DIM[labels])
            if key == "currentFinal":
                picture = border_overlay(picture, lookup, patches)
            result["views"][key].append(encoded(picture))
            result["pick"][key].append(visible_regions(lookup, ids[key]))


def layer_metrics(name, surface, fields, checks, result):
    area = surface.area_faces
    for key, labels in fields.items():
        sizes = [r["area"] for r in result["regions"][key]]
        shares = np.bincount(labels, weights=area, minlength=3) / surface.area
        result["metrics"][key] = dict(compact=shares[0], sweep=shares[1], plate=shares[2], regions=len(sizes),
                                      tiny_area=sum(a for a in sizes if a < .01),
                                      agreement=np.average(labels == checks[key], weights=area))
        result["zones"].extend(dict(method=key, **z) for z in zone_results(name, surface, labels))


def current_layers(info, surface, historical, result, current):
    name = info["specimen"]
    if name not in ROUTES:
        return
    record = next(r for r in manifest(current) if r["specimen"] == name)
    if record["surface_sha256"] != info["surface_sha256"] or record["extractor"] != ROUTES[name]:
        raise ValueError("Current and historical classification sources do not match")
    result["route"] = dict(extractor=record["extractor"], centres=record["centres"], patches=record["segments"])
    with ZipFile(current / "face-labels.zip") as archive:
        with np.load(io.BytesIO(archive.read(name + ".npz"))) as arrays:
            add_layers(name, surface, historical, arrays, result)


def add_layers(name, surface, historical, arrays, result):
    patches = arrays["segments"]
    if not np.array_equal(patches, historical["segments"]):
        raise ValueError("Native CGAL patch correspondence changed")
    former = [voted(historical[k], patches, surface.area_faces) for k in ("E17", "E17_check")]
    fields = dict(currentE17=arrays["E17"], currentFinal=arrays["dimension"], previousFinal=former[0])
    checks = dict(currentE17=arrays["E17_check"], currentFinal=arrays["dimension_check"], previousFinal=former[1])
    populate_views(surface, fields, patches, result)
    layer_metrics(name, surface, fields, checks, result)


def bone_column(axes, case):
    for ax, layer in zip(axes, ("currentE17", "currentFinal")):
        ax.imshow(Image.open(io.BytesIO(base64.b64decode(case["views"][layer][0]))))
        ax.axis("off")
    name = {"cgal":"CGAL", "mattopo":"MATTopo"}[case["route"]["extractor"]]
    axes[0].set_title(case["title"] + " · " + name)


def comparison_figure(data, path):
    fig = Figure(figsize=(12, 5.8), facecolor="#f8f8f2")
    FigureCanvasAgg(fig)
    for axes, name in zip(fig.subplots(2, 4).T, ROUTES):
        bone_column(axes, data[name])
    fig.text(.04, .92, "Initial E17", weight="bold")
    fig.text(.04, .48, "After the patch vote", weight="bold")
    legend = "Purple · 0D compact     Orange · 1D sweep     Teal · 2D sheet     Dark lines · Candidate patch boundaries"
    fig.text(.5, .02, legend, ha="center")
    fig.subplots_adjust(left=.035, right=.99, top=.85, bottom=.065, hspace=.26, wspace=.025)
    fig.savefig(path, dpi=140)
