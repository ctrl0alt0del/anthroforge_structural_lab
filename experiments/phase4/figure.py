"""Plot measured Phase 4 guides in the source mesh coordinate system."""
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.figure import Figure

from inputs import ROOT
from phase0 import load
from phase1_web.figures import camera


def sheet(axis,r,folder,project):
    polygons = []
    for c in r["charts"]:
        with np.load(folder/(c["geometry"]+".npz")) as g:
            polygons.append(project(g["mid"])[g["faces"]])
    tris = np.vstack(polygons)
    order = np.argsort(tris[:,:,2].mean(axis=1))
    axis.add_collection(PolyCollection(tris[order,:,:2],facecolors="#a1cdbd",edgecolors="#337869",linewidths=.22))


def curve(axis,r,folder,project):
    with np.load(folder/"trunks"/(r["trunk"]["paths"][0]["geometry"]+".npz")) as g:
        centers = g["centers"]
        rings = centers[:,None,:] + g["contours"] @ g["axes"]
        paths = [project(np.vstack((a,a[0])))[:,:2] for a in rings if np.isfinite(a).all()]
        axis.add_collection(LineCollection(paths,colors="#b58a58",linewidths=.9))
        axis.plot(*project(centers)[:,:2].T,color="#874b27",linewidth=2.5)


def panel(axis,case,folder,title,caption):
    surface = load(ROOT/case["reference_surface"].replace(chr(92),"/"))
    basis,center,span = camera(surface,"oblique")
    def project(points):
        return (points@basis-center)/span
    xyz = project(surface.vertices)
    axis.add_collection(PolyCollection(xyz[surface.faces,:2],facecolors="#e0e4db",edgecolors="none",antialiased=False))
    r = case["regions"][0]
    (curve if r["dimension"]==1 else sheet)(axis,r,folder,project)
    axis.set(xlim=(-.51,.51),ylim=(-.36,.36),aspect="equal")
    axis.axis("off")
    axis.set_title(title,fontsize=16,color="#1b4038",weight="bold")
    axis.text(.5,-.015,caption,transform=axis.transAxes,ha="center",va="top",fontsize=10,color="#24463e")


def figure(results,folder,target):
    cases = {c["specimen"]:c for c in results}
    fig = Figure(figsize=(11,3.3),facecolor="#f8f8f2")
    FigureCanvasAgg(fig)
    panels = [("rib","Rib · 1D","34 sections on the longest tree path\nNo intersecting pairs after the edit"),
              ("bent_plate","Bent plate · 2D","One connected middle chart\nAll three UV methods passed"),
              ("scapula","Scapula · 2D","Multiple overlapping middle charts\nWhole-region sheet failed")]
    for ax,(name,title,note) in zip(fig.subplots(1,3),panels):
        panel(ax,cases[name],folder,title,note)
    fig.subplots_adjust(left=.015,right=.985,top=.84,bottom=.19,wspace=.12)
    fig.savefig(target,dpi=145)
