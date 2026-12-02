"""Draw the known generating geometry of the three dimensional controls."""
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.figure import Figure

from phase0 import load
from phase1_web.figures import camera
from render import load_ma


def draw_control(axis, specimen, centre_file, title, detail):
    surface = load(specimen)
    xyz, faces, edges, points, _ = load_ma(centre_file)
    axes, center, span = camera(surface, "oblique")
    projected = ((surface.vertices @ axes - center) / span)[:, :2]
    guides = ((xyz @ axes - center) / span)[:, :2]
    axis.add_collection(PolyCollection(projected[surface.faces], facecolors="#e0e6e0", edgecolors="none", antialiased=False))
    draw_guide(axis, guides, faces, edges, points)
    axis.set(xlim=(-.53,.53), ylim=(-.39,.39), aspect="equal")
    axis.axis("off")
    axis.set_title(title, fontsize=16, weight="bold", color="#183c35")
    axis.text(.5,-.01,detail,transform=axis.transAxes,ha="center",va="top",fontsize=11,color="#28423d")


def draw_guide(axis, xy, faces, edges, points):
    if len(faces):
        axis.add_collection(PolyCollection(xy[faces],facecolors="#a8d4c8",edgecolors="#176459",linewidths=.55))
    if len(edges):
        axis.add_collection(LineCollection(xy[edges],colors="#90491e",linewidths=3))
    if len(points):
        axis.scatter(*xy[points].T,s=85,color="#67448c",zorder=3)


def guide_figure(cases, output):
    sphere = next(case for case in cases if case["specimen"] == "sphere")
    root = Path("benchmarks/phase0-v2/synthetic_source")
    items = [(Path(sphere["surface"]),Path(sphere["medial"]),"0D · Point","A centre for a compact volume"),
             (root/"curved_tube.obj",root/"curved_tube.ma","1D · Curve","A path for a changing cross-section"),
             (root/"bent_plate.obj",root/"bent_plate.ma","2D · Sheet","A surface for a plate with thickness")]
    fig = Figure(figsize=(10,2.8),facecolor="#f8f8f2")
    FigureCanvasAgg(fig)
    for axis, item in zip(fig.subplots(1,3),items):
        draw_control(axis,*item)
    fig.subplots_adjust(left=.015,right=.985,bottom=.14,top=.84,wspace=.12)
    fig.savefig(output, dpi=160)
