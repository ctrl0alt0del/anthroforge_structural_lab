"""Render benchmark inputs, medial complexes and reconstructed solids on shared cameras."""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.figure import Figure
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from phase0 import load, mesh
from phase1_fidelity import grid
from medial_volume import voxelize, surface_from_mask
from render import load_ma

ROOT = Path("benchmarks/phase1-comparison")
OUTPUT = Path("runs/phase1-report-figures")
COLORS = {"source": (0.90, 0.83, 0.68), "medial": (0.33, 0.90, 0.73), "solid": (0.58, 0.79, 0.94)}
MODES = ("broad", "oblique")


def principal_axes(surface):
    _, basis = np.linalg.eigh(np.cov(surface.vertices.T))
    if np.linalg.det(basis) < 0:
        basis[:, 0] *= -1
    return basis


def camera(surface, view):
    basis = principal_axes(surface)[:, [2, 1, 0]]
    angle = np.radians(44 if view == "oblique" else 0)
    c, s = np.cos(angle), np.sin(angle)
    axes = basis @ np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    points = surface.vertices @ axes
    center = (points.min(axis=0) + points.max(axis=0)) / 2
    span = max(np.ptp(points[:, 0]), np.ptp(points[:, 1]) * 1.48) * 1.09
    return axes, center, span


def canvas(span):
    figure = Figure(figsize=(5.2, 3.52), dpi=110)
    figure.patch.set_alpha(0)
    FigureCanvasAgg(figure)
    axes = figure.add_axes([0, 0, 1, 1], frameon=False)
    axes.set_xlim(-span/2, span/2)
    axes.set_ylim(-span/2/1.477, span/2/1.477)
    axes.set_axis_off()
    return figure, axes


def shaded(axes, coords, faces, kind):
    tris = coords[faces]
    normal = np.cross(tris[:, 1]-tris[:, 0], tris[:, 2]-tris[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-18)
    normal *= np.where(normal[:, 2:3] < 0, -1, 1)
    light = np.clip(normal @ [-.42, .48, .70], 0, 1)
    color = np.array(COLORS[kind]) * (.39 + .69*light[:, None])
    order = np.argsort(tris[:, :, 2].mean(axis=1))
    edges = (.07,.25,.22,.40) if kind == "medial" and len(faces) < 15000 else "face"
    polys = PolyCollection(tris[order, :, :2], facecolors=color[order], edgecolors=edges,
                           linewidths=.28 if kind == "medial" else .16, antialiaseds=True)
    axes.add_collection(polys)


def render(path, camera_data, vertices, faces, kind, edges=(), isolated=()):
    axes, center, span = camera_data
    coords = vertices @ axes - center
    fig, panel = canvas(span)
    if len(faces):
        shaded(panel, coords, faces, kind)
    if len(edges):
        panel.add_collection(LineCollection(coords[edges, :2], colors="#77eed4", linewidths=1.2))
    if len(isolated):
        panel.scatter(*coords[isolated, :2].T, s=3.5, c="#ffbc71", linewidth=0)
    fig.canvas.draw()
    picture = Image.fromarray(np.asarray(fig.canvas.buffer_rgba()))
    picture.save(path, "WEBP", quality=88, method=4)
    fig.clear()


def solid_surface(surface, medial, measurement):
    v, f, e, isolated, r = medial
    basis = principal_axes(surface)
    reference = mesh(surface.vertices @ basis, surface.faces)
    balls = np.column_stack((v @ basis, r))
    origin, pitch, shape = grid(reference, balls, measurement["resolution"])
    balls[:, :3] -= origin
    mask = voxelize(shape, balls / pitch, f, e, isolated)
    if int(mask.sum()) != measurement["occupied"]:
        raise ValueError("Display reconstruction differs from the recorded occupancy")
    solid = surface_from_mask(mask, origin, pitch)
    return solid.vertices @ basis.T, solid.faces


def capture(record, key, surface, cameras):
    medial = load_ma(Path(record["medial"]))
    measurement = record["measurements"][-1]
    solid = solid_surface(surface, medial, measurement) if measurement.get("occupied", 0) else None
    verts, faces, edges, isolated, _ = medial
    for view, camera_data in cameras.items():
        render(OUTPUT/f"{key}-medial-{view}.webp", camera_data, verts, faces, "medial", edges, isolated)
        if solid is not None:
            render(OUTPUT/f"{key}-solid-{view}.webp", camera_data, *solid, "solid")


def specimen(name):
    surface = load(Path("benchmarks/phase0-v2/meshes")/name/"baseline.obj")
    cameras = {view: camera(surface, view) for view in MODES}
    for view, camera_data in cameras.items():
        render(OUTPUT/f"{name}-source-{view}.webp", camera_data, surface.vertices, surface.faces, "source")
    for group in ("official", "baseline", "sensitivity"):
        for file in sorted((ROOT/group).glob(f"*-{name}.json")):
            key = f"{group}-{file.stem}"
            capture(json.loads(file.read_text()), key, surface, cameras)
    print(name, flush=True)


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for folder in sorted(Path("benchmarks/phase0-v2/meshes").iterdir()):
        if folder.is_dir():
            specimen(folder.name)
