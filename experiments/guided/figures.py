"""Illustrate measured feature contrast, local material loss and the marked ridge."""
import sys
from pathlib import Path

from run import OUT, load, np, source
from score import BENCH
from guidance import stroke_owners
from phase2_e07 import read_json
from phase2_gates import memberships
from render import load_ma
from matplotlib.collections import PolyCollection

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"phase2"))
from illustrations import CORAL, INK, PAPER, TEAL, Line2D, feature_frame, locator, outline, plt, save, slice_grid


def bars(rows):
    fig,ax = plt.subplots(figsize=(9.5,4.8),facecolor=PAPER)
    y = np.arange(8)
    auto,marked = [[r[m]["final_positive"]*100 for r in rows[:8]] for m in ("auto","simulated")]
    ax.hlines(y,marked,auto,color="#b9c9c3",lw=3)
    ax.scatter(auto,y,color="#a04b2f",s=50,label="Automatic with crossing checks")
    ax.scatter(marked,y,color=TEAL,s=50,label="Same method + one centred click")
    ax.axvline(20,color=INK,ls="--",lw=1,label="Maximum residual bump")
    ax.set(yticks=y,yticklabels=[r["name"].replace("_"," ").title() for r in rows[:8]],xlim=(-2,102))
    ax.invert_yaxis(); ax.set_xlabel("Added-layer probes still distinguished from the smooth control (%)")
    ax.set_title("What one click removed",loc="left",weight="bold",fontsize=16)
    ax.legend(loc="upper center",bbox_to_anchor=(.5,-.14),ncol=3,frameon=False,fontsize=9)
    fig.subplots_adjust(left=.15,right=.97,bottom=.22,top=.90)
    save(fig,BENCH/"residual.png")


def slice_panel(ax, smooth, raised, frame, path, title):
    center,across,up,local,height = frame
    x,y,p = slice_grid(local,across,up,center,height)
    mask = memberships(path,p).reshape(x.shape)
    ax.contourf(x,y,mask,levels=[.5,1.1],colors=["#80afa0"])
    if mask.any() and not mask.all():
        ax.contour(x,y,mask,levels=[.5],colors=[TEAL],linewidths=1)
    outline(ax,smooth,center,across,up,INK,"dashed")
    outline(ax,raised,center,across,up,CORAL,"solid")
    ax.set(xlim=(x.min(),x.max()),ylim=(y.min(),y.max()),title=title)
    ax.tick_params(labelsize=8)


def section_row(axes, name):
    smooth,raised = [load(source(name,a)[1]) for a in ("base","auto")]
    frame = feature_frame(smooth,raised)
    locator(axes[0],raised,frame,name.replace("_"," ").title())
    for ax,arm,title in zip(axes[1:],["auto","simulated"],["Automatic","With centred click"]):
        slice_panel(ax,smooth,raised,frame,OUT/name/arm/"result.ma",title)


def sections():
    fig,axes = plt.subplots(2,3,figsize=(11.4,6.2),facecolor=PAPER,gridspec_kw={"width_ratios":[.8,1.25,1.25]})
    for row,name in zip(axes,["femur","curved_tube"]):
        section_row(row,name)
    handles = [Line2D([],[],color=CORAL,label="Raised surface"),Line2D([],[],color=INK,ls="--",label="Hidden smooth surface"),
               Line2D([],[],color="#80afa0",lw=8,label="Material inside output")]
    fig.legend(handles=handles,ncol=3,loc="lower center",frameon=False)
    fig.subplots_adjust(left=.035,right=.98,bottom=.12,top=.93,hspace=.48,wspace=.30)
    save(fig,BENCH/"local-cuts.png")


def ridge(row):
    raised = load(source("plate_control","auto")[1])
    folder,_ = source("plate_control","auto")
    model = load_ma(folder/"original.ma")
    vertices = row["simulated"]["record"]["mark"]["vertices"]
    owners = sorted(stroke_owners(raised,model,vertices))
    fig,ax = plt.subplots(figsize=(8.3,3.2),facecolor=PAPER)
    ax.add_collection(PolyCollection(raised.triangles[:,:,:2],facecolors="#dce4da",edgecolors="none"))
    ax.scatter(*model[0][owners,:2].T,s=34,color=TEAL,label="Protected medial owners")
    ax.plot(*raised.vertices[vertices,:2].T,color=CORAL,lw=2.5,label="Stroke on raised plate")
    ax.autoscale(); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title(f"Ridge stroke and its {len(owners)} original medial owners",loc="left",weight="bold",fontsize=14)
    ax.legend(loc="lower center",bbox_to_anchor=(.5,-.24),ncol=2,frameon=False)
    fig.subplots_adjust(bottom=.20)
    save(fig,BENCH/"ridge.png")


if __name__=="__main__":
    data = read_json(BENCH/"results.json")
    bars(data)
    sections()
    ridge(data[-1])
