"""Map original Phase 2 centres to each reduced model without inventing SAT ancestry."""
import io

import numpy as np

from phase2_branches import removals, terminal_branches
from render import load_ma


def contraction_map(size, row, moves):
    count = size - row["centres"]
    if count > len(moves):
        raise ValueError("Incomplete contraction history")
    parent = np.arange(size)
    for removed,survivor in moves[:count][::-1]:
        parent[removed] = parent[survivor]
    live = np.unique(parent)
    return live,np.searchsorted(live,parent)


def subset_map(size, live, prefix=0):
    origin = np.r_[np.full(prefix,-1,int),live]
    dest = np.full(size,-1,int)
    dest[live] = np.arange(len(live))+prefix
    return origin,dest


def correspondence(folder, row, model, groups, branches):
    size = len(model[0])
    key,arm = row["method"],row["arm"]
    if key == "E07":
        allowed = [b for b in branches if np.ptp(groups[b["vertices"]])==0]
        removed,_ = removals(allowed,float(row["setting"]))
        return subset_map(size,np.setdiff1d(np.arange(size),removed))
    if key == "E10":
        faces,edges = model[1:3]
        mixed = [a[np.ptp(groups[a],axis=1)!=0].ravel() for a in (faces,edges)]
        live = np.unique(np.concatenate(mixed))
        return subset_map(size,live,row["centres"]-len(live))
    return contraction_map(size,row,np.load(folder/arm/(key+"-moves.npy")))


def records(folder, surface, data):
    model = load_ma(folder/"original.ma")
    branches = terminal_branches(folder/"original.ma",np.linalg.norm(surface.extents))
    arrays = {}
    with np.load(folder/"centre-groups.npz") as labels:
        for row in data["results"]:
            origin,dest = correspondence(folder,row,model,labels[row["arm"]],branches)
            xyz = load_ma(folder/row["arm"]/row["file"])[0]
            if not np.allclose(model[0][origin[origin>=0]],xyz[origin>=0],atol=1e-12,rtol=0):
                raise ValueError("Output centre order changed")
            key = "_".join(row[k] for k in ("arm","method","setting"))
            arrays[key+"_origin"],arrays[key+"_destination"] = origin.astype(np.int32),dest.astype(np.int32)
    stream = io.BytesIO()
    np.savez_compressed(stream,**arrays)
    return stream.getvalue()
