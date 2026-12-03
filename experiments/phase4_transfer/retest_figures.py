"""Render the measured facing surfaces, native medial charts and an actual UV map."""
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import PolyCollection
from matplotlib.figure import Figure
from matplotlib import colormaps

from charts import disk_parts, parameterize
from native_charts import oriented_chart


def triangles(axis, points, faces, color, wire=False):
    polys = points[faces]
    order = np.argsort(polys[:, :, 2].mean(axis=1), kind="stable")
    polygons = PolyCollection(polys[order, :, :2], facecolors=np.asarray(color)[order],
                              edgecolors="#25453f" if wire else "none", linewidths=.5, antialiaseds=wire)
    axis.add_collection(polygons)


def frame(axis, title, width=.51, height=.35):
    axis.set(xlim=(-width, width), ylim=(-height, height), aspect="equal")
    axis.axis("off")
    axis.set_title(title, fontsize=12, color="#203f38")


def wall_view(axis, data, title):
    points = (data["vertices"] @ data["axes"] - data["center"]) / data["span"]
    faces, types = data["faces"], data["colors"]
    palette = np.array(["#dce2da", "#be6845", "#5a9c88"])
    triangles(axis, points, faces, np.repeat(palette[:1], len(faces)))
    chosen = types > 0
    triangles(axis, points, faces[chosen], palette[types[chosen]])
    frame(axis, title)


def native_views(axes, data, camera):
    vertices, faces = data["vertices"], data["faces"]
    parts = list(disk_parts(vertices, faces, np.arange(len(faces))))
    patches = [oriented_chart(vertices, faces[part]) for part in parts]
    largest = int(np.argmax([p.area for p in patches]))
    colors = np.empty((len(faces), 4))
    for i, part in enumerate(parts):
        colors[part] = colormaps["tab20"](i % 20)
    points = (vertices @ camera["axes"] - camera["center"]) / camera["span"]
    triangles(axes[0], points, faces, colors, True)
    frame(axes[0], "Native 5% sheet by chart")
    uv_view(axes[1], patches[largest], colors[parts[largest][0]])


def uv_view(axis, patch, color):
    uv = parameterize(patch.vertices, patch.faces, "uniform")
    points = np.column_stack((uv, np.zeros(len(uv))))
    triangles(axis, points, patch.faces, np.tile(color, (len(patch.faces), 1)), True)
    frame(axis, f"Largest chart in UV · {len(patch.faces)} faces", 1.1, 1.1)


def figure(run, name, destination):
    fig = Figure(figsize=(6.7, 4.6), facecolor="#f8f8f3")
    FigureCanvasAgg(fig)
    axes = fig.subplots(2, 2)
    with np.load(run / (name + "-restored-0%.npz")) as full:
        wall_view(axes[0, 0], full, "Wall pairing · 0% tolerance")
    with np.load(run / (name + "-restored-5%.npz")) as reduced:
        wall_view(axes[0, 1], reduced, "Wall pairing · 5% tolerance")
        with np.load(run / (name + "-medial.npz")) as native:
            native_views(axes[1], native, reduced)
    fig.subplots_adjust(left=.01, right=.99, bottom=.015, top=.93, wspace=.04, hspace=.28)
    fig.savefig(destination, dpi=156)
