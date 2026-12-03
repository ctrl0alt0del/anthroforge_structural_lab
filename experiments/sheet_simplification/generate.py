"""Generate all four arms at identical absolute tolerances on the two routed sheet cases."""
import argparse
import json
from pathlib import Path
import numpy as np
from common import BONES, LEVELS, COMPARISONS, case, interpolate, save
from contractions import reduce_guarded
from hu import join


def cohen(model, tol, output):
    import wildmeshing
    v,f,_,_,r = model
    rel = tol/np.linalg.norm(np.ptp(v,axis=0))
    data = dict(V=v,cells={"triangle":{"connectivity":f}})
    options = dict(input="sheet",target_abs=1,eps_rel=rel,boundary_eps_rel=rel,num_threads=1)
    outputs,_ = wildmeshing.qslim(options,{"sheet":data})
    out = outputs["mesh"]
    points,faces = out["V"],out["cells"]["triangle"]["connectivity"]
    radius = interpolate(points,v,f,r)[1]
    save(output,points,faces,radius)
    return dict(engine="wildmeshing 2.0.0 QSlim with exact envelope predicates")


def run(name, method, folder):
    info,bone,original,_,_ = case(name)
    path = folder/name
    for level,frac in enumerate(LEVELS):
        output = path/f"{method}-{level}.ma"
        tol = frac*np.linalg.norm(bone.extents)
        if method=="Cohen":
            stats = cohen(original,tol,output)
        elif method=="Hu":
            stats = join(name,path,level,output)
        else:
            stats = reduce_guarded(original,method,tol,output)
        stats.update(source=info["medial_sha256"],frac=frac)
        output.with_suffix(".json").write_text(json.dumps(stats))
        print(name,method,frac,stats,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("bone",choices=BONES)
    parser.add_argument("method",choices=COMPARISONS)
    args = parser.parse_args()
    run(args.bone,args.method,args.folder)
