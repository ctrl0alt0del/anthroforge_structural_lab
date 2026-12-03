"""Construct Phase 4 coordinates on the active model or guarded feature edit."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import trimesh
from scipy.sparse.linalg import ArpackNoConvergence
from scipy.spatial import cKDTree

from lab_data import reduced, represented, study, triangles
from lab_feature import changed
from lab_sheet import current, restored
from lab_tools import tool_surface
from assembly import compact_screen, curve_screen
from charts import disk_parts, parameterize, quality
from checks import compact, compact_stability, curve_stability
from curves import curve_region, curve_geometry
from cgal_loft.loft import segments
from guide_transfer import original_mapping, owners
from inputs import crossed, transformed
from run_phase4 import poses
from sheets import closest_faces, corner_pairs, edit_sheet, envelope, facing_faces
from trunks import evaluate, forest_paths


@lru_cache(maxsize=8)
def domain(name, arm, method, level, use, feature, dim):
    _,source,_,fields,_ = study(name)
    if use=="sheet":
        surface = restored(name,level,feature)
    elif use=="tool":
        surface = tool_surface(*feature)
    elif use=="edit":
        surface = changed(*feature)[0]
    elif use=="reduced" and dim==2:
        surface = represented(name,arm,method,level)
    else:
        return source,fields["region"]
    ids = fields["region"]
    labels = ids[closest_faces(source,surface.triangles_center)] if np.ptp(ids) else np.full(len(surface.faces),ids[0])
    return surface,labels


def routed_graph(name,arm,method,level,use,surface,feature=None):
    info,source,original,_,lineage = study(name)
    mapping = original_mapping(info,source,original)
    model = original
    if use=="sheet":
        model = current(name,level,feature)[0]
        if not len(model[2]):
            raise ValueError("The selected sheet has no free 1D guide for this region.")
        return model[0],model[2],cKDTree(model[0]).query(surface.vertices)[1]
    if use!="original":
        _,model = reduced(name,arm,method,level)
        mapping = lineage["_".join((arm,method,level,"destination"))][mapping]
    if use in ("edit","tool"):
        mapping = mapping[cKDTree(source.vertices).query(surface.vertices)[1]]
    return model[0],model[2],mapping


def station_data(path,out):
    with np.load(out/(path["geometry"]+".npz")) as saved:
        c,s,axes,uv = [saved[k] for k in ("centers","s","axes","contours")]
        rings = c[:len(uv),None,:]+uv@axes[:len(uv)]
        sections = [dict(center=p.tolist(),uv=u.tolist(),axes=a.tolist()) if np.isfinite(u).all() else None
                    for p,u,a in zip(c,uv,axes)]
        groups = segments(sections,path["closed"])
        base,edit = curve_geometry(groups,c,s[-1])
        station_ids = {id(sec):i for i,sec in enumerate(sections) if sec is not None}
        order = [station_ids[id(sec)] for g in groups for sec in g["sections"]]
        return dict(centres=c.tolist(),axes=axes.tolist(),order=order,rings=[r.tolist() if np.isfinite(r).all() else None for r in rings],
                    lengths=s[:len(uv)].tolist(),loft=loft_pair(base,edit))


def loft_pair(base,edit):
    if not base:
        return None
    original,changed_mesh = [trimesh.util.concatenate(parts) for parts in (base,edit)]
    return dict(**triangles(original.vertices,original.faces),edited=triangles(changed_mesh.vertices,[])["points"])


def measure_curve(pair,ids,rid,labels,out,policy):
    if policy=="branches":
        return [curve_region(s,ids,rid,g,labels,out,"p"+str(i)) for i,(s,g) in enumerate(pair)]
    nodes,edges,_ = pair[0][1]
    paths = forest_paths(nodes,edges[np.all(labels[edges]==rid,axis=1)])
    if not paths:
        raise ValueError("This region has no supported tree path.")
    return [evaluate(s,ids,rid,g,paths,out,"p"+str(i)) for i,(s,g) in enumerate(pair)]


def curve_coordinates(args,surface,ids,rid,policy):
    graph = routed_graph(*args[:5],surface,args[5])
    labels = owners(surface,ids,graph)
    with TemporaryDirectory() as tmp:
        out = Path(tmp)
        first,second = measure_curve(poses(surface,graph),ids,rid,labels,out,policy)
        first["stability"] = curve_stability(out,first,second)
        paths = [station_data(p,out) for p in first["paths"] if "geometry" in p]
        score = curve_screen(first)
        return dict(kind="curve",paths=paths,passed=score["passed"],stations=score["stations"],faults=score["station_faults"],
                    coverage=first["source_coverage"],crossings=first["solid_crossings"],editedCrossings=first["edited_crossings"])


def compact_coordinates(surface,ids,rid):
    with TemporaryDirectory() as tmp:
        out,faces = Path(tmp),np.flatnonzero(ids==rid)
        records = [compact(s,rid,faces,out,str(i)) for i,s in enumerate((surface,transformed(surface)))]
        first = records[0]
        first["stability"] = compact_stability(out,*records)
        with np.load(out/"0.npz") as data:
            geometry = triangles(surface.vertices[data["source_vertices"]],data["faces"])
            return dict(kind="compact",geometry=geometry,edited=triangles(data["edited"],[])["points"],
                        passed=compact_screen(first)["passed"],crossings=first["edited_crossings"],centre=data["center"].tolist())


@lru_cache(maxsize=5)
def paired(args,rid):
    surface,ids = domain(*args,2)
    candidates = facing_faces(surface,np.flatnonzero(ids==rid))
    kept,skin,delta = corner_pairs(surface,ids,candidates)
    if not len(kept):
        raise ValueError("No opposing walls support a middle sheet for this region.")
    ordered = sorted(disk_parts(surface.vertices,surface.faces,kept),key=lambda part:-surface.area_faces[part].sum())
    vertices,local = np.unique(surface.faces[kept],return_inverse=True)
    mid = skin+delta
    coverage = surface.area_faces[kept].sum()/surface.area_faces[candidates].sum()
    return mid,delta,ordered,coverage,crossed(mid[vertices],local.reshape(-1,3))


def chart_geometry(mid,faces,delta,method):
    uv = parameterize(mid,faces,method)
    score = quality(mid,faces,uv)
    moved,thicker = edit_sheet(mid,faces,delta,uv)
    xyz,hull = envelope(mid,faces,delta)
    bend,_ = envelope(moved,faces,delta)
    thick,_ = envelope(mid,faces,thicker)
    return dict(geometry=triangles(xyz,hull),bend=triangles(bend,[])["points"],thick=triangles(thick,[])["points"],
                uv=uv.tolist(),triangles=faces.tolist(),thickness=(2*np.linalg.norm(delta,axis=1)).tolist(),
                folds=score["flips"]+score["collapsed"],overlaps=score["overlaps"])


def sheet_coordinates(args,surface,rid,index,method):
    mid,delta,parts,coverage,crossings = paired(args,rid)
    if type(index)!=int or not 0<=index<len(parts):
        raise ValueError("Select an available sheet chart.")
    ids,faces = np.unique(surface.faces[parts[index]],return_inverse=True)
    faces = faces.reshape(-1,3)
    try:
        chart = chart_geometry(mid[ids],faces,delta[ids],method)
    except (ValueError,np.linalg.LinAlgError,ArpackNoConvergence) as exc:
        raise ValueError(f"{method} failed on chart {index+1}: {exc}. Choose another solver.") from exc
    return dict(kind="sheet",charts=len(parts),coverage=coverage,crossings=crossings,**chart)


@lru_cache(maxsize=12)
def coordinates(args,rid,policy,chart,solver):
    fields = study(args[0])[3]
    dim = np.unique(fields["dimension"][fields["region"]==rid]).item()
    surface,ids = domain(*args,dim)
    if not np.any(ids==rid):
        raise ValueError("No faces remain assigned to this region.")
    if dim==0:
        return compact_coordinates(surface,ids,rid)
    if dim==1:
        return curve_coordinates(args,surface,ids,rid,policy)
    return sheet_coordinates(args,surface,rid,chart,solver)
