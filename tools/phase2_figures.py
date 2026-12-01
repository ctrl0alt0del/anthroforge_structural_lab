"""Render measured scapula tradeoffs, the ridge cross-section, and paired perturbations."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np
from trimesh.intersections import mesh_plane

from phase0 import load
from phase2_e07 import read_json
from phase2_gates import memberships

COLORS = {"E08":"#a35c18","E09":"#067f78","E11":"#7e61a0","E12":"#286297","E13":"#242f3c"}
NAMES = {"E08":"Radius","E09":"Coverage","E11":"Persistence","E12":"Removal cost","E13":"Combined"}


def scapula(ax, root):
    r = read_json(root/"scapula-mattopo-baseline/record.json")
    for label,levels in r["experiments"].items():
        scores = [r["original"]["measurements"][-1]["iou"],*[v["measurements"][-1]["iou"] for v in levels]]
        ax.plot([100,75,50,25],np.array(scores)*100,"o-",color=COLORS[label],ms=4,label=NAMES[label])
    q = read_json(root/"qmat-scapula/metrics.json")
    ax.scatter(50,100*q["measurements"][-1]["iou"],marker="x",s=65,color="#aa3355",label="Q-MAT",zorder=4)
    ax.set(xlabel="Original medial vertices kept (%)",ylabel="Volume overlap with scapula (%)",
           xlim=(104,21),xticks=[100,75,50,25],ylim=(60,100))
    ax.legend(ncols=2,fontsize=8,frameon=False,loc="lower left")
    ax.grid(axis="y",alpha=.2)


def cross_section(ax, root, variant, color):
    folder = root/f"plate_control-mattopo-{variant}"
    r = read_json(folder/"record.json")
    ref = load(Path(r["reference"]))
    lines = mesh_plane(ref,[1,0,0],[.001,0,0])
    ax.add_collection(LineCollection(lines[:,:,1:],colors=color,linewidths=2,label=variant.title()+" input"))
    y,z = np.meshgrid(np.linspace(-.19,.19,240),np.linspace(.008,.137,110))
    q = np.column_stack((np.full(y.size,.001),y.ravel(),z.ravel()))
    mask = memberships(folder/"E13-50.ma",q).reshape(y.shape)
    ax.contour(y,z,mask.astype(float),levels=[.5],colors=[color],linestyles="--",linewidths=1.6)
    ax.plot([],[],"--",color=color,label=variant.title()+" reduced")


def geometry(root, output):
    fig,(a,b) = plt.subplots(1,2,figsize=(11.3,4.5),layout="constrained")
    scapula(a,root)
    a.set_title("Scapula simplification",loc="left",weight="bold")
    for variant,color in (("smooth","#935b35"),("ridge","#087c76")):
        cross_section(b,root,variant,color)
    b.set(xlabel="Across the plate (model units)",ylabel="Height (model units)",
          xlim=(-.19,.19),ylim=(.008,.137),aspect="equal")
    b.set_title("Cross-section through the ridge",loc="left",weight="bold")
    b.legend(ncols=2,fontsize=8,frameon=False,loc="upper center",bbox_to_anchor=(.5,-.32))
    fig.savefig(output/"geometry.png",dpi=170,facecolor="white")
    plt.close(fig)


def perturbations(gates, output):
    rows = [r for r in gates["controls"] if r["experiment"]=="E13" and r["variant_case"][1]=="mattopo"
            and r["variant_case"][2] in ("bump_small","ridge")]
    rows.sort(key=lambda r:(r["variant_case"][2]=="ridge",r["variant_case"][0]))
    fig,ax = plt.subplots(figsize=(9.5,4),layout="constrained")
    x = np.arange(len(rows))
    for offset,field,color,label in ((-.19,"raw_positive","#a2b6bf","Before"),(.19,"final_positive","#107c74","After")):
        ax.bar(x+offset,[100*r[field] for r in rows],.36,color=color,label=label)
    names = [r["variant_case"][0].replace("_"," ") if r["variant_case"][2]!="ridge" else "long ridge" for r in rows]
    ax.set(xticks=x,xticklabels=names,ylabel="Positive paired probes (%)",ylim=(0,106))
    ax.legend(frameon=False,ncols=2)
    ax.grid(axis="y",alpha=.16)
    fig.savefig(output/"perturbations.png",dpi=170,facecolor="white")
    plt.close(fig)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    geometry(args.run,args.output)
    perturbations(read_json(args.output/"gates.json"),args.output)
