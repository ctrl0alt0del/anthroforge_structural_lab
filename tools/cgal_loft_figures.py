"""Render measured lofts and a replayed single-ring edit in registered coordinates."""
from pathlib import Path
import json
import numpy as np
from matplotlib.collections import LineCollection
from PIL import Image
from cgal_loft.benchmark import occupancy
from cgal_loft.loft import groups, solids, world
from medial_volume import surface_from_mask
from phase0 import load, write_json
from phase1_web.figures import OUTPUT, MODES, camera, canvas, render
from replay_cgal_loft import edit_ring, read_model
from benchmark_cgal_loft import CASES, OUTPUT as RECORDS


def strokes(panel, lines, view, color, width):
    axes, center, _ = view
    coords = [(points @ axes - center)[:, :2] for points in lines]
    panel.add_collection(LineCollection(coords, colors=color, linewidths=width))


def wire(path, model, view):
    fig, panel = canvas(view[-1])
    rings = [world(s) for group in groups(model) for s in group["sections"]]
    strokes(panel, [np.vstack((r, r[0])) for r in rings], view, "#81e6c3", .85)
    strokes(panel, [np.array(b["guide"]) for b in model["branches"]], view, "#ffc27f", 1.55)
    fig.canvas.draw()
    Image.fromarray(np.asarray(fig.canvas.buffer_rgba())).save(path, "WEBP", quality=90)
    fig.clear()


def render_variant(surface, case, variant):
    key = variant["configuration"]
    model = read_model(RECORDS/case/"profiles.zip", key)
    _, basis, origin, pitch, mask = occupancy(surface, solids(model), 216)
    if int(mask.sum()) != variant["measurements"][-1]["occupied"]:
        raise ValueError(f"Display occupancy mismatch for {case}/{key}")
    iso = surface_from_mask(mask, origin, pitch)
    for mode in MODES:
        view = camera(surface, mode)
        prefix = OUTPUT/f"loft-{case}-{key}"
        wire(f"{prefix}-rings-{mode}.webp", model, view)
        render(f"{prefix}-solid-{mode}.webp", view, iso.vertices @ basis.T, iso.faces, "solid")


def rib_edits(surface):
    rows = []
    for scale in (.75, 1., 1.25):
        model = read_model(RECORDS/"rib/profiles.zip", "24x32")
        group, station = edit_ring(model, scale)
        sections = groups(model)[group]["sections"]
        _, _, _, pitch, mask = occupancy(surface, solids(model), 216)
        coords = np.array(sections[station]["uv"])
        rows.append(dict(scale=scale, group=group, station=station, controls=coords.tolist(),
                         occupied=int(mask.sum()), volume=float(mask.sum()*pitch**3)))
    write_json(RECORDS/"rib/edit.json", rows)


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for case in CASES:
        source = load(Path("benchmarks/phase0-v2/meshes")/case/"baseline.obj")
        for entry in json.loads((RECORDS/case/"results.json").read_text())["variants"]:
            render_variant(source, case, entry)
        if case == "rib":
            rib_edits(source)
        print("Rendered", case, flush=True)
