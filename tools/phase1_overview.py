"""Plot source surfaces and medial centres/edges/faces in a shared specimen PCA view."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
import numpy as np
from phase0 import load
from render import load_ma

OFFICIAL = Path("runs/phase1-official")
FINAL = Path("runs/phase1-final")
ROOT = Path("benchmarks/phase1-comparison")
METHODS = ["Reference", "CGAL", "Q-MAT", "MATFP", "MATTopo"]


def geometry(name):
    mesh = load(Path("benchmarks/phase0-v2/meshes")/name/"baseline.obj")
    _, axes = np.linalg.eigh(np.cov(mesh.vertices.T))
    basis = axes[:, [2, 1]]
    points = (mesh.vertices - mesh.centroid) @ basis
    return mesh, basis, points


def draw_medial(ax, path, centroid, basis):
    vertices, faces, edges, isolated, _ = load_ma(path)
    points = (vertices - centroid) @ basis
    if len(faces):
        ax.add_collection(PolyCollection(points[faces], facecolors="#338878", edgecolors="none"))
    if len(edges):
        ax.add_collection(LineCollection(points[edges], colors="#193e55", linewidths=0.65))
    if len(isolated):
        ax.scatter(*points[isolated].T, s=1, c="#a95022")


def overlay(axis, method, name, centroid, basis):
    root = FINAL if method == "mattopo" else OFFICIAL
    path = root / method / name / "result.ma"
    if method == "mattopo" and not path.is_file():
        path = Path("runs/phase1-batch")/"mattopo-raw"/name/"result.ma"
        axis.text(.5,-.08,"Raw only · thinning failed",ha="center",transform=axis.transAxes,fontsize=8)
    draw_medial(axis, path, centroid, basis)


def row(axes, name):
    mesh, basis, points = geometry(name)
    for axis, method in zip(axes, ["reference","cgal","qmat","matfp","mattopo"]):
        color = "#798692" if method == "reference" else "#e4e9eb"
        axis.add_collection(PolyCollection(points[mesh.faces], facecolors=color, edgecolors="none"))
        if method != "reference":
            overlay(axis, method, name, mesh.centroid, basis)
        axis.set_aspect("equal")
        limits(axis, points)
    axes[0].set_ylabel(name.replace("_"," ").capitalize(), rotation=0, ha="right", va="center")


def limits(axis, points):
    low, high = points.min(axis=0), points.max(axis=0)
    pad = max(high-low)*.05
    axis.set_xlim(low[0]-pad, high[0]+pad)
    axis.set_ylim(low[1]-pad, high[1]+pad)
    axis.set_xticks([])
    axis.set_yticks([])
    for spine in axis.spines.values():
        spine.set_visible(False)


def plot(names, file):
    figure, axes = plt.subplots(len(names),len(METHODS),figsize=(12,8))
    for cells, name in zip(axes, names):
        row(cells, name)
    for axis, title in zip(axes[0], METHODS):
        axis.set_title(title, fontsize=12)
    figure.subplots_adjust(left=.11,right=.99,top=.94,bottom=.07,hspace=.19,wspace=.14)
    figure.text(.12,.025,"Gray: input silhouette     Green: medial faces     Blue: free edges     Orange: isolated centres")
    figure.savefig(ROOT/file, dpi=150)
    plt.close(figure)


if __name__ == "__main__":
    plot(["rib","femur","scapula","pelvis"], "anatomy.png")
    plot(["curved_tube","bent_plate","branch","ring"], "controls.png")
