"""Matched source, fitted and edited views in the original bone frame."""
import io
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import PolyCollection
from matplotlib.figure import Figure
from atlas_images import camera_settings
from parameters import edited, geometry, handles
from phase0 import mesh


def paint(ax, model, frame, color):
    axes, center, radius = frame
    pts = (model.vertices@axes-center)/radius
    tri = pts[model.faces]
    order = np.argsort(tri[:,:,2].mean(1))
    light = np.abs(model.face_normals @ axes @ np.array([-.3,.4,.83]))
    colors = np.array(color)[None,:]*(.58+.42*np.clip(light,0,1))[:,None]
    ax.add_collection(PolyCollection(tri[order,:,:2], facecolors=colors[order], edgecolors="none",antialiaseds=False))
    ax.set(xlim=(-1.06,1.06),ylim=(-.73,.73),aspect="equal")
    ax.axis("off")


def camera_frame(source, target, name):
    axes = camera_settings(source,name)[0]
    xy = target.vertices[np.unique(target.faces)]@axes
    return axes,(xy.min(0)+xy.max(0))/2,max(np.ptp(xy[:,0]),1.48*np.ptp(xy[:,1]))/2


def controls_view(ax, p, selected, frame):
    axes, center, radius = frame
    points = (handles(p)[0]@axes-center)/radius
    ax.scatter(*points[:,:2].T,s=5,c="#f4b950",linewidths=.25,edgecolors="#573b25")
    ax.scatter(*points[selected,:2],s=18,c="#a62f1d")


def draw_triptych(fig, meshes, frame, p, i):
    titles = ("Reference skin","Primitive and controls","After one control edit")
    colors = ((.80,.74,.62),(.40,.67,.60),(.39,.64,.61))
    for ax,s,title,color in zip(fig.subplots(1,3),meshes,titles,colors):
        paint(ax,s,frame,color)
        ax.set_title(title,fontsize=10,color="#244139")
        if s is meshes[1]:
            controls_view(ax,p,i,frame)


def figure(name, region, ctx):
    _,source,original,fields,_ = ctx
    target = source if region["dimension"]==2 else mesh(source.vertices,source.faces[fields["region"]==region["region"]])
    row = region["candidates"][region["preview"]]
    p, i = row["primitive"],row["edit_handle"]
    after = edited(p,i,1.,110.,np.linalg.norm(source.extents))
    body, changed = [geometry(item,source,original)[0] for item in (p,after)]
    frame = camera_frame(source,target,name)
    fig = Figure(figsize=(9,2.3),facecolor="#f8f8f3",layout="constrained")
    FigureCanvasAgg(fig)
    draw_triptych(fig,(target,body,changed),frame,p,i)
    buf=io.BytesIO()
    fig.savefig(buf,format="png",dpi=128)
    return buf.getvalue()
