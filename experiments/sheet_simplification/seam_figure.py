"""Plot three verified hip sheets in the screenshot camera, with matched local windows."""
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from common import checked_ma, incidence
from seam_relax import guide


def plot_sheet(ax, model, view):
    edges,_,degree = incidence(model[1])
    projected = model[0]@view
    for group,color in ((degree==1,"#b65a2b"),(degree>2,"#176b74")):
        ax.add_collection(LineCollection(projected[edges[group]],colors=color,linewidths=1.5))


def window(ax, points):
    lo,hi = points.min(axis=0),points.max(axis=0)
    pad = max(.007,.13*np.max(hi-lo))
    ax.set(xlim=(lo[0]-pad,hi[0]+pad),ylim=(lo[1]-pad,hi[1]+pad),aspect="equal")
    ax.set_facecolor("#edf1ea")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color("#cbd3ca")


def figure_row(axes, site, models, scores, source):
    base = source["base"][0]
    view = source["camera"][:,:2]
    curve = guide(base,site,np.linspace(0.,1.,201))@view
    bounds = np.vstack((base[site["path"]]@view,curve))
    for ax,(key,model) in zip(axes,models.items()):
        plot_sheet(ax,model,view)
        ax.plot(*curve.T,color="#536854",linewidth=.9,linestyle=(0,(3,3)))
        window(ax,bounds)
        value = scores[key]["sites"][site["name"]]["height"]*100
        ax.set_xlabel(f"{value:.2f}%",fontsize=10,labelpad=2)


def draw_figure(archive, scores, source, target):
    stages = {r["stage"]:r for r in scores["rows"]}
    keys = ("previous","strong-flap","wide")
    models = {k:checked_ma(archive,"pelvis/"+k+".ma",stages[k]["sha256"]) for k in keys}
    fig = Figure(figsize=(8.4,7.6),dpi=150,facecolor="#f7f7f0",layout="constrained")
    FigureCanvasAgg(fig)
    panels = fig.subplots(4,3)
    for row,site in zip(panels,source["marks"]["sites"]):
        figure_row(row,site,models,stages,source)
        row[0].set_ylabel(site["name"].capitalize(),fontsize=12,weight="bold",rotation=0,ha="right",va="center")
    for ax,title in zip(panels[0],("Before","Full · 1.5% limit","Full · 3% limit")):
        ax.set_title(title,fontsize=13,weight="bold")
    fig.supxlabel("Dashed lines show the guides. Labels give maximum 3D deviation as % of the hip diagonal.",fontsize=9)
    fig.savefig(target)
