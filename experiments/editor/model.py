"""Applied recipes are evaluated from immutable Phase 2 inputs, in source coordinates."""
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path.cwd()
sys.path[:0] = [str(Path(__file__).resolve().parents[1]/"guided"),str(ROOT/"tools")]
from run import HOMOLOGY, NAMES, ROOT as CASES, load, load_ma, np, read_json, simulated
from guidance import fair_target, shrink_radii, stroke_owners
from guarded import GuardedComplex, guarded

CASES_BY_ID = {n:(n,"baseline") for n in NAMES if n!="plate_control"}
CASES_BY_ID.update(femur_bump=("femur","bump_small"), ridge=("plate_control","ridge"))


@dataclass
class Specimen:
    path: Path
    surface: object
    model: tuple
    scores: np.ndarray
    original: dict
    ma: bytes
    hint: dict | None
    basis: np.ndarray
    center: np.ndarray
    scale: float


@lru_cache(maxsize=3)
def specimen(key):
    name,variant = CASES_BY_ID[key]
    folder = CASES/f"{name}-mattopo-{variant}"
    record = read_json(folder/"record.json")
    path = Path(record["reference"])
    surface = load(path)
    _,basis = np.linalg.eigh(np.cov(surface.vertices.T))
    basis = basis[:,::-1].copy()
    basis[:,-1] *= np.linalg.det(basis)
    points = surface.vertices @ basis
    hint = simulated(name,surface,path) if variant!="baseline" else None
    with np.load(folder/"scores.npz") as scores:
        return Specimen(path,surface,load_ma(folder/"original.ma"),scores["E13"],record["original"],
                        (folder/"original.ma").read_bytes(),hint,basis,points.min(0)/2+points.max(0)/2,np.linalg.norm(np.ptp(points,axis=0)))


def recipe(key, raw):
    keep,marks = raw["budget"],raw["marks"]
    if type(keep)!=int or keep not in (50,75,100) or not isinstance(marks,list) or len(marks)>40:
        raise ValueError("Choose a supported budget and at most 40 marks.")
    size = len(specimen(key).surface.vertices)
    return keep,tuple(mark(m,size) for m in marks)


def mark(data, size):
    action,ids,depth = data["action"],data["vertices"],data["depth"]
    if not isinstance(ids,list) or not 1<=len(ids)<=64 or any(type(i)!=int or not 0<=i<size for i in ids):
        raise ValueError("Invalid surface mark.")
    if type(depth)!=int or depth not in range(0,101,10):
        raise ValueError("Choose a depth from 0 to 100 in increments of ten.")
    if action=="smooth" and len(ids)==1 or action=="keep" and len(set(ids))>=2:
        return action,tuple(ids),depth
    raise ValueError("Place one smoothing point or trace a ridge.")


@lru_cache(maxsize=48)
def radius_delta(key, vertex):
    case = specimen(key)
    target,info = fair_target(case.surface,vertex)
    amended = shrink_radii(case.surface,target,case.model)
    return case.model[-1]-amended[-1],info["radius"]


@lru_cache(maxsize=32)
def owners(key, ids):
    case = specimen(key)
    return stroke_owners(case.surface,case.model,ids)


def adjusted(key, marks):
    case = specimen(key)
    loss = np.zeros_like(case.model[-1])
    anchors = set()
    for action,ids,depth in marks:
        if action=="keep":
            anchors.update(owners(key,ids))
        else:
            loss = np.maximum(loss,radius_delta(key,ids[0])[0]*(depth/100))
    if anchors:
        locked = GuardedComplex(case.model,anchors).locked
        loss[list(locked)] = 0
    return (*case.model[:-1],case.model[-1]-loss),anchors


@lru_cache(maxsize=16)
def result(key, spec):
    case = specimen(key)
    budget,marks = spec
    if budget==100 and not marks:
        return case.model,case.ma,case.original,None
    model,anchors = adjusted(key,marks)
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"result.ma"
        report = guarded(model,case.scores,anchors,case.path,path,HOMOLOGY,key in ("ring","pelvis"),budget/100)
        return load_ma(path),path.read_bytes(),report["measurement"],report["attempts"][-1]


def metrics(model, report, check):
    fine = report["measurements"][-1]
    return dict(vertices=len(model[0]),faces=len(model[1]),iou=fine["iou"],betti=report["topology"]["betti_z2"],
                crossings=check["crossings"] if check else None,opening=(fine.get("projected_hole") or {}).get("reference_opening_covered"))
