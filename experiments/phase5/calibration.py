"""Replay the Phase 0 bent-plate generator through the same regional fit and edit screen."""
import hashlib
import json
import numpy as np
from study5 import ROOT
from assessment import evaluate
from plates import plate_fit
from phase0 import load
from render import load_ma


def bent_plate():
    base = ROOT/"benchmarks/phase0-v2"
    folder = base/"meshes/bent_plate"
    surface = load(folder/"baseline.obj")
    ma = base/"synthetic_source/bent_plate.ma"
    xyz,faces,edges,points,radii = load_ma(ma)
    transform = np.array(json.loads((folder/"source.json").read_text())["normalization"])
    model = xyz@transform[:3,:3].T+transform[:3,3],faces,edges,points,radii*np.linalg.norm(transform[:3,0])
    p = dict(plate_fit(model,None,.035*np.linalg.norm(surface.extents)),family="Trimmed spline · coarse")
    score = evaluate(p,surface,model,surface,model)
    return dict(specimen="bent_plate", guide=hashlib.sha256(ma.read_bytes()).hexdigest(),
                skin=hashlib.sha256((folder/"baseline.obj").read_bytes()).hexdigest(),family=p["family"],**score)
