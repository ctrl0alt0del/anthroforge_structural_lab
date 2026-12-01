"""Illustrate the measured Phase 2 geometries, coverage losses, and local feature tests."""
import argparse
import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import vtk
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from scipy import ndimage
from trimesh.intersections import mesh_plane

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from medial_volume import reference_mask, voxelize
from phase0 import load, mesh
from phase1_extract import signed_distance
from phase1_fidelity import grid, holes, opening
from phase1_web.figures import camera, principal_axes, shaded
from phase2_e07 import read_json
from phase2_gates import layer_samples, memberships
from render import load_ma

PAPER, INK, MUTED = "#fcfcf8", "#16352f", "#44645c"
TEAL, CORAL = "#246a60", "#c04323"
LOSS = LinearSegmentedColormap.from_list("missed", ["#bfddd0", "#f5cb86", "#e87845", "#992a2a"])
LABELS = {"original":"Original MATTopo", "E07":"Terminal length", "E08":"Relative radius",
          "E09":"Surface coverage", "E10":"Scale axis", "E11":"Persistence",
          "E12":"Removal cost", "E13":"Combined score"}


def label(axis, heading, detail):
    axis.text(.5,1.09,heading,transform=axis.transAxes,ha="center",color=INK,weight="bold",fontsize=12)
    axis.text(.5,1.005,detail,transform=axis.transAxes,ha="center",color=MUTED,fontsize=9)


def panel(axis, points):
    lo, hi = points[:,:2].min(axis=0), points[:,:2].max(axis=0)
    pad = max(hi-lo)*.055
    axis.set(xlim=(lo[0]-pad,hi[0]+pad),ylim=(lo[1]-pad,hi[1]+pad),aspect="equal")
    axis.set_axis_off()


def save(figure, path):
    figure.savefig(path,dpi=170,facecolor=PAPER)
    plt.close(figure)


def graph_panel(axis, source, transform, model):
    verts, _, edges, isolated, _ = model
    xyz = verts @ transform
    projected = (source.vertices @ transform)[source.faces,:2]
    axis.add_collection(PolyCollection(projected,facecolors="#e3eae4",edgecolors="none",antialiaseds=False))
    axis.add_collection(LineCollection(xyz[edges,:2],colors="#794323",linewidths=1.45))
    if len(isolated):
        axis.scatter(*xyz[isolated,:2].T,color="#794323",s=8)


def setup_structure_axes(axes, xyz):
    for axis in axes:
        panel(axis,xyz)


def structure_figure(root, output):
    folder = root/"scapula-mattopo-baseline"
    source = load(Path(read_json(folder/"record.json")["reference"]))
    view = camera(source,"broad")[0]
    xyz = source.vertices @ view
    fig, axes = plt.subplots(1,4,figsize=(12.6,3.45),facecolor=PAPER)
    setup_structure_axes(axes,xyz)
    shaded(axes[0],xyz,source.faces,"source")
    label(axes[0],"Input scapula","Reference surface")
    graph = load_ma(root/"scapula-cgal-baseline/original.ma")
    graph_panel(axes[1],source,view,graph)
    label(axes[1],"CGAL guide",f"{len(graph[0]):,} graph vertices")
    sheet_panels(axes[2:],folder,view)
    fig.subplots_adjust(left=.015,right=.985,top=.82,bottom=.04,wspace=.04)
    save(fig,output/"scapula-structures.png")


def sheet_panels(axes, folder, view):
    for ax,file,title in zip(axes,("original.ma","E13-50.ma"),("Original MATTopo","After simplification")):
        vertices,faces,edges,_,_ = load_ma(folder/file)
        xyz = vertices @ view
        shaded(ax,xyz,faces,"medial")
        if len(edges):
            ax.add_collection(LineCollection(xyz[edges,:2],colors=TEAL,linewidths=.7))
        label(ax,title,f"{len(vertices):,} vertices  ·  {len(faces):,} triangles")


def lattice(source, coordinates, radii):
    basis = principal_axes(source)
    rotated = mesh(source.vertices @ basis,source.faces)
    bounds = np.column_stack((coordinates @ basis,radii))
    origin,pitch,shape = grid(rotated,bounds,216)
    expected = reference_mask(rotated,origin,pitch,shape)
    return basis,origin,pitch,expected


def solid_mask(model, frame):
    verts,faces,edges,isolated,radii = model
    basis,origin,pitch,expected = frame
    balls = np.column_stack((verts @ basis-origin,radii))/pitch
    return voxelize(expected.shape,balls,faces,edges,isolated)


def method_model(folder, key):
    if key=="E10":
        with np.load(folder/"scale-axes.npz") as z:
            balls = z["r144_s1.25"]
        return balls[:,:3],np.empty((0,3),int),np.empty((0,2),int),np.arange(len(balls)),balls[:,3]
    if key=="E07":
        level = next(r for r in read_json(folder/"E07.json") if r["cutoff"]==.05)
        return load_ma(folder/level["file"])
    return load_ma(folder/("original.ma" if key=="original" else f"{key}-50.ma"))


def loss_panel(axis, model, frame, key):
    expected = frame[-1]
    actual = solid_mask(model,frame)
    error = actual ^ expected
    depth = (expected | actual).sum(axis=0)
    fraction = np.divide(error.sum(axis=0),depth,out=np.zeros_like(depth,float),where=depth>0)
    axis.imshow(np.ma.masked_where(depth==0,fraction),origin="lower",cmap=LOSS,vmin=0,vmax=1,interpolation="nearest")
    axis.set_axis_off()
    title = LABELS[key] if key=="original" else f"{key}  {LABELS[key]}"
    iou = 1-error.sum()/depth.sum()
    label(axis,title,f"{iou:.2%} volume overlap")
    return iou


def verify_overlap(folder, key, measured):
    if key=="E10":
        return  # Its archived measurement uses the native scale-axis lattice.
    record = read_json(folder/"record.json")
    level = record["original"] if key in ("original","E07") else next(r for r in record["experiments"][key] if r["retain"]==.5)
    if not np.isclose(measured,level["measurements"][-1]["iou"],rtol=0,atol=1e-12):
        raise ValueError(f"Display occupancy disagrees with archived {key} overlap")


def loss_figure(root, output):
    folder = root/"scapula-mattopo-baseline"
    source = load(Path(read_json(folder/"record.json")["reference"]))
    models = {key: method_model(folder,key) for key in LABELS}
    frame = lattice(source,np.vstack([m[0] for m in models.values()]),np.concatenate([m[-1] for m in models.values()]))
    fig,axes = plt.subplots(2,4,figsize=(12,6.1),facecolor=PAPER)
    for ax,key in zip(axes.flat,LABELS):
        score = loss_panel(ax,models[key],frame,key)
        verify_overlap(folder,key,score)
    fig.subplots_adjust(left=.02,right=.98,top=.91,bottom=.16,hspace=.36,wspace=.08)
    key = fig.colorbar(plt.cm.ScalarMappable(cmap=LOSS),cax=fig.add_axes([.31,.075,.38,.026]),orientation="horizontal")
    key.set_ticks([0,.25,.5,.75,1],labels=["0%","25%","50%","75%","100%"])
    key.set_label("Share of occupied depth where input and output disagree",fontsize=10)
    save(fig,output/"scapula-methods.png")


def feature_frame(base, variant):
    shift = variant.vertices-base.vertices
    peak = np.linalg.norm(shift,axis=1).argmax()
    up = shift[peak]/np.linalg.norm(shift[peak])
    local = layer_samples(base,variant)-base.vertices[peak]
    tangent = local-np.outer(local @ up,up)
    _,directions = np.linalg.eigh(np.cov(tangent.T))
    across = directions[:,1].copy()
    across -= up*np.dot(across,up)
    across /= np.linalg.norm(across)
    return base.vertices[peak],across,up,local,np.linalg.norm(shift[peak])


def slice_grid(local, across, up, center, height):
    width = max(np.max(np.abs(local @ across))*1.5,1e-5)
    lower = -max(.25*height,.10*width)
    x,y = np.meshgrid(np.linspace(-width,width,420),np.linspace(lower,1.30*height,170))
    samples = center + x.ravel()[:,None]*across + y.ravel()[:,None]*up
    return x,y,samples


def outline(axis, surface, center, across, up, color, style):
    segments = mesh_plane(surface,np.cross(across,up),center)-center
    xy = np.stack((segments @ across,segments @ up),axis=-1)
    axis.add_collection(LineCollection(xy,colors=color,linewidths=1.7,linestyles=style))


def section(axis, base, variant, folders, feature, row):
    center,across,up,local,height = feature
    x,y,points = slice_grid(local,across,up,center,height)
    layer = (signed_distance(base)(points)>0) & (signed_distance(variant)(points)<0)
    positive = ~memberships(folders[0]/"E13-50.ma",points) & memberships(folders[1]/"E13-50.ma",points)
    image = np.where(layer,np.where(positive,2,1),0).reshape(x.shape)
    axis.pcolormesh(x,y,image,cmap=ListedColormap([PAPER,"#f0c38c","#367d72"]),vmin=0,vmax=2,shading="nearest")
    outline(axis,base,center,across,up,INK,"dashed")
    outline(axis,variant,center,across,up,INK,"solid")
    axis.set(xlim=(x.min(),x.max()),ylim=(y.min(),y.max()),xlabel="Across feature (model units)",ylabel="Height (model units)")
    axis.tick_params(labelsize=8)
    axis.set_title(f"Local cut   ·   {row['final_positive']:.2%} positive across all probes",color=INK,fontsize=11)


def locator(axis, variant, feature, name):
    center,_,up,_,_ = feature
    directions = principal_axes(variant).T[::-1]
    h = next(v for v in directions if abs(np.dot(v,up))<.92)
    h = h-up*np.dot(h,up)
    h /= np.linalg.norm(h)
    view = np.column_stack((h,np.cross(up,h),up))
    points = (variant.vertices-center) @ view
    panel(axis,points)
    shaded(axis,points,variant.faces,"source")
    axis.scatter(0,0,facecolors="none",edgecolors=CORAL,s=150,lw=1.8)
    axis.set_title(name,color=INK,weight="bold",fontsize=12)


def feature_legend(fig):
    handles = [Line2D([],[],color=INK,ls="--",label="Base surface"),Line2D([],[],color=INK,label="Raised surface"),
               Patch(color="#367d72",label="Added layer distinguished"),Patch(color="#f0c38c",label="Added layer undistinguished")]
    fig.legend(handles=handles,loc="lower center",ncol=2,frameon=False,fontsize=9)


def feature_figure(root, output):
    gates = read_json(output/"gates.json")["controls"]
    fig,axes = plt.subplots(2,2,figsize=(9.2,6),facecolor=PAPER,gridspec_kw={"width_ratios":[.85,1.45]})
    for panels,(name,variant,title) in zip(axes,[("femur","bump_small","Femur with added bump"),("plate_control","ridge","Plate with added ridge")]):
        row = next(r for r in gates if r["experiment"]=="E13" and r["variant_case"]==[name,"mattopo",variant])
        folders = [root/"-".join(row[k]) for k in ("base_case","variant_case")]
        base,changed = [load(Path(read_json(p/"record.json")["reference"])) for p in folders]
        feature = feature_frame(base,changed)
        locator(panels[0],changed,feature,title)
        section(panels[1],base,changed,folders,feature,row)
    fig.subplots_adjust(left=.035,right=.974,top=.94,bottom=.19,hspace=.65,wspace=.22)
    feature_legend(fig)
    save(fig,output/"bump-and-ridge.png")


def opening_panels(axes, root, name):
    folder = root/f"{name}-mattopo-baseline"
    record = read_json(folder/"record.json")
    reference = load(Path(record["reference"]))
    model = load_ma(folder/"E13-50.ma")
    frame = lattice(reference,model[0],model[-1])
    expected,actual = frame[-1],solid_mask(model,frame)
    stats = opening(expected,actual)
    measured = next(r for r in record["experiments"]["E13"] if r["retain"]==.5)
    if stats!=measured["measurements"][-1]["projected_hole"]:
        raise ValueError(f"Opening replay mismatch on {name}")
    show_opening(axes,expected,actual,stats,name)


def show_opening(axes, expected, actual, stats, name):
    direction = stats["axis"]
    regions,_ = ndimage.label(holes(expected,direction))
    region = regions == np.argmax(np.bincount(regions.ravel())[1:])+1
    recovered = region & holes(actual,direction)
    for ax,mask,col,title in zip(axes,(expected,actual),("#cabf9f","#95c2ae"),("Input","Reduced")):
        colors = ListedColormap([PAPER,col,"#185d55",CORAL])
        labels = mask.any(axis=direction).astype(int)
        labels[region] = 2
        if title=="Reduced":
            labels[region & ~recovered] = 3
        ax.imshow(labels.T,origin="lower",interpolation="nearest",cmap=colors,vmin=0,vmax=3)
        ax.set_axis_off()
        text = "Reference opening" if title=="Input" else f"{stats['reference_opening_covered']:.2%} remained open"
        label(ax,f"{name.title()}  ·  {title}",text)


def openings_figure(root, output):
    fig,axes = plt.subplots(1,4,figsize=(11.6,3.55),facecolor=PAPER)
    opening_panels(axes[:2],root,"ring")
    opening_panels(axes[2:],root,"pelvis")
    fig.subplots_adjust(left=.02,right=.98,top=.8,bottom=.06,wspace=.12)
    save(fig,output/"projected-openings.png")


def segment_for(triangles):
    a,b = [0.0]*3,[0.0]*3
    coplanar = vtk.reference(0)
    hit = vtk.vtkIntersectionPolyDataFilter.TriangleTriangleIntersection(
        *triangles[0],*triangles[1],coplanar,a,b,[0.,0.],1e-10)
    if hit and not coplanar.get() and np.linalg.norm(np.subtract(b,a))>1e-9:
        return np.array([a,b])
    return None


def crossing_pair(output, verts, faces):
    with (output/"embedding.csv").open(encoding="utf8",newline="") as file:
        row = next(r for r in csv.DictReader(file) if (r["experiment"],r["specimen"])==("E13","scapula"))
    candidates = []
    for pair in json.loads(row["examples"]):
        face_ids = faces[pair]
        if np.intersect1d(*face_ids).size:
            continue
        triangles = verts[face_ids]
        segment = segment_for(triangles)
        if segment is not None:
            candidates.append((np.linalg.norm(segment[1]-segment[0]),pair,triangles,segment))
    return max(candidates,key=lambda item:item[0])[1:]


def pair_view(triangles, segment):
    normals = np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    normals /= np.linalg.norm(normals,axis=1)[:,None]
    if np.dot(*normals)<0:
        normals[1] *= -1
    sight = normals.sum(axis=0)
    sight /= np.linalg.norm(sight)
    horizontal = segment[1]-segment[0]
    horizontal /= np.linalg.norm(horizontal)
    return np.column_stack((horizontal,np.cross(sight,horizontal),sight))


def local_pair(axis, triangles, segment, ids):
    view = pair_view(triangles,segment)
    points = triangles @ view
    panel(axis,points.reshape(-1,3))
    colors = ["#158775","#e98d43"]
    axis.add_collection(PolyCollection(points[:,:,:2],facecolors=colors,edgecolors=colors,alpha=.65,linewidths=1.5))
    axis.plot(*(segment @ view)[:,:2].T,color="#482558",lw=3,solid_capstyle="round")
    label(axis,"Intersecting faces",f"Faces {ids[0]} and {ids[1]}")


def cut_pair(axis, triangles, segment):
    view = pair_view(triangles,segment)
    midpoint = segment.mean(axis=0)
    distances = []
    for triangle,color in zip(triangles,("#158775","#e98d43")):
        triangle_mesh = mesh(triangle,[[0,1,2]])
        section = mesh_plane(triangle_mesh,view[:,0],midpoint)
        xy = (section-midpoint) @ view[:,1:]
        distances.extend(np.linalg.norm(xy.reshape(-1,2),axis=1))
        axis.add_collection(LineCollection(xy,colors=color,linewidths=3))
    radius = min(distances)*1.5
    axis.set(xlim=(-radius,radius),ylim=(-radius*.7,radius*.7),aspect="equal")
    axis.set_axis_off()
    axis.scatter(0,0,color="#482558",s=32,zorder=4)
    label(axis,"Magnified cross-section","Cut perpendicular to the intersection")


def crossing_figure(root, output):
    folder = root/"scapula-mattopo-baseline"
    verts,faces,*_ = load_ma(folder/"E13-50.ma")
    source = load(Path(read_json(folder/"record.json")["reference"]))
    ids,triangles,segment = crossing_pair(output,verts,faces)
    view = camera(source,"broad")[0]
    fig,axes = plt.subplots(1,3,figsize=(10.4,3.7),facecolor=PAPER)
    panel(axes[0],source.vertices @ view)
    shaded(axes[0],verts @ view,faces,"medial")
    axes[0].scatter(*(segment.mean(axis=0) @ view)[:2],s=105,facecolor="none",edgecolor=CORAL,lw=2)
    label(axes[0],"Reduced scapula","Location of one crossing")
    local_pair(axes[1],triangles,segment,ids)
    cut_pair(axes[2],triangles,segment)
    fig.subplots_adjust(left=.03,right=.965,top=.78,bottom=.075,wspace=.2)
    save(fig,output/"sheet-intersection.png")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    for draw in (structure_figure,loss_figure,feature_figure,openings_figure,crossing_figure):
        draw(args.run,args.output)
