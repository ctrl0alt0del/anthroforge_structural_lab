"""Evaluate candidate deletions on a single fixed lattice and export their induced complex."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from model import HOMOLOGY, load_ma, metrics, specimen, read_json
from features import CASES, CASES_BY_ID, all_edges, candidates
from display import geometry
from guarded import acceptable
from intersections import intersection_report
from guidance import mesh
from medial_volume import surface_from_mask, voxelize
from phase1_fidelity import grid
from phase2_gates import probe_all
from phase2_scores import simplices
from phase2_suite import measurement


def subset(model, removed):
    keep = np.ones(len(model[0]),bool)
    keep[list(removed)] = False
    mapping = np.cumsum(keep)-1
    faces,edges = model[1],all_edges(model)
    faces = mapping[faces[keep[faces].all(axis=1)]]
    edges = mapping[edges[keep[edges].all(axis=1)]]
    sheet = {tuple(v) for v in all_edges((None,faces,np.empty((0,2),int)))}
    free = np.asarray([e for e in edges if tuple(e) not in sheet],int).reshape(-1,2)
    isolated = np.setdiff1d(np.arange(keep.sum()),edges.ravel())
    return model[0][keep],faces,free,isolated,model[-1][keep]


def lattice_mask(model, lattice):
    origin,pitch,shape = lattice
    balls = np.column_stack((model[0]-origin,model[-1]))/pitch
    return voxelize(shape,balls,model[1],model[2],model[3])


@lru_cache(maxsize=10)
def reference(key):
    case = specimen(key)
    balls = np.column_stack((case.model[0],case.model[-1]))
    lattice = grid(case.surface,balls,160)
    return lattice,lattice_mask(case.model,lattice)


def inside(model, points):
    balls = np.column_stack((model[0],model[-1]))
    query = np.column_stack((points,np.zeros(len(points))))
    return probe_all(query,balls,simplices(model))


@lru_cache(maxsize=10)
def catalogue(key):
    case = specimen(key)
    name,variant = CASES_BY_ID[key]
    guide = load_ma(CASES/f"{name}-cgal-{variant}"/"original.ma")
    lattice,original = reference(key)
    found = []
    for tip,ids,length in candidates(key):
        part = subset(case.model,ids)
        loss = original & ~lattice_mask(part,lattice)
        point = guide[0][[tip]]
        if loss.sum()>=8 and inside(case.model,point)[0] and not inside(part,point)[0]:
            found.append(dict(id=tip,centres=len(ids),length=length,**footprint(case,lattice,original,loss)))
    return sorted(found,key=lambda x:(x["fraction"],x["id"]))


def footprint(case, lattice, original, loss):
    origin,pitch,_ = lattice
    xyz = origin+np.argwhere(loss)*pitch
    view = (xyz @ case.basis-case.center)/case.scale
    low,high = view.min(axis=0),view.max(axis=0)
    return dict(fraction=len(xyz)/int(original.sum()),center=((low+high)/2).tolist(),span=float(np.linalg.norm(high-low)))


def selection(key, values):
    if not isinstance(values,list) or len(values)>64 or any(type(x)!=int for x in values):
        raise ValueError("Invalid feature selection.")
    available = {row["id"] for row in catalogue(key)}
    if not set(values)<=available:
        raise ValueError("This feature is unavailable on the selected specimen.")
    return tuple(sorted(set(values)))


@lru_cache(maxsize=32)
def removal(key, selected):
    case = specimen(key)
    if not selected:
        return case.model,case.ma,metrics(case.model,case.original,None)
    removed = {v for tip,ids,_ in candidates(key) if tip in selected for v in ids}
    part = subset(case.model,removed)
    verify_tips(key,part,selected)
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"pruned.ma"
        save_subset(path,case.ma,removed,part)
        return part,path.read_bytes(),validate(key,part,path)


def save_subset(path, source, removed, part):
    rows = source.splitlines()
    original_count = int(rows[0].split()[0])
    vertices = [row for i,row in enumerate(rows[1:1+original_count]) if i not in removed]
    faces,edges = part[1],all_edges(part)
    records = [f"{len(vertices)} {len(edges)} {len(faces)}".encode(),*vertices]
    records.extend(f"e {a} {b}".encode() for a,b in edges)
    records.extend(f"f {a} {b} {c}".encode() for a,b,c in faces)
    path.write_bytes(b"\n".join(records)+b"\n")


def verify_tips(key, model, selected):
    name,variant = CASES_BY_ID[key]
    points = load_ma(CASES/f"{name}-cgal-{variant}"/"original.ma")[0]
    tips = [r["id"] for r in catalogue(key)]
    retained = inside(model,points[tips])
    if not np.array_equal(retained,~np.isin(tips,selected)):
        raise ValueError("The selection also affects another listed tip. Change the combination and preview again.")


def validate(key, model, path):
    report = measurement(specimen(key).path,path,HOMOLOGY)
    crossings = intersection_report(mesh(model[0],model[1]))["pair_count"]
    before = specimen(key).original["measurements"]
    unchanged = all(a["solid_voxel_betti"]==b["solid_voxel_betti"] for a,b in zip(before,report["measurements"]))
    if crossings or not unchanged or not acceptable(report,key in ("pelvis","ring")):
        raise ValueError("This combination failed the sheet topology or opening check. Try fewer features.")
    return metrics(model,report,dict(crossings=crossings))


def skin(case, lattice, mask):
    if not mask.any():
        return None
    surface = surface_from_mask(mask,*lattice[:2])
    return geometry(case,surface.vertices,surface.faces)


@lru_cache(maxsize=32)
def shape(key, chosen):
    lattice,original = reference(key)
    case = specimen(key)
    model,_,stats = removal(key,chosen)
    mask = lattice_mask(model,lattice) if chosen else original
    if np.any(mask & ~original):
        raise ValueError("Pruning unexpectedly added material.")
    return mask,dict(solid=skin(case,lattice,mask),sheet=geometry(case,*model[:4]),metrics=stats,
                     marks=dict(smooth="",keep=""))


def removed_sheet(key, chosen):
    model = specimen(key).model
    deleted = {v for tip,ids,_ in candidates(key) if tip in chosen for v in ids}
    mask = np.isin(np.arange(len(model[0])),list(deleted))
    faces = model[1][mask[model[1]].any(axis=1)]
    edges = model[2][mask[model[2]].any(axis=1)]
    ids = np.unique(np.r_[faces.ravel(),edges.ravel(),np.flatnonzero(mask)])
    if not len(ids):
        return None
    return geometry(specimen(key),model[0][ids],np.searchsorted(ids,faces),np.searchsorted(ids,edges),
                    np.searchsorted(ids,model[3][mask[model[3]]]))


def comparison(key, chosen):
    lattice,original = reference(key)
    _,before = shape(key,())
    new,after = shape(key,chosen)
    loss = original & ~new
    return dict(before=before,after=after,loss=skin(specimen(key),lattice,loss),lostSheet=removed_sheet(key,chosen),
                lost=int(loss.sum()),originalVoxels=int(original.sum()))


def exported(key, chosen, kind):
    if kind=="ma":
        return "application/octet-stream",removal(key,chosen)[1]
    if kind!="obj":
        raise ValueError("Choose MA or OBJ format.")
    lattice,_ = reference(key)
    mask,_ = shape(key,chosen)
    surface = surface_from_mask(mask,*lattice[:2])
    return "text/plain",surface.export(file_type="obj").encode("utf8")


def signature(key):
    name,variant = CASES_BY_ID[key]
    graph = read_json(CASES/f"{name}-cgal-{variant}"/"record.json")
    return specimen(key).original["sha256"]+"."+graph["original"]["sha256"]
