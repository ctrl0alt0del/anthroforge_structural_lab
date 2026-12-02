"""Apply the original seven simplifiers with the same supplied boundary policy."""
import numpy as np

from boundary_inputs import ROOT
from phase1_extract import write_ma
from phase2_branches import removals, write_reduced
from phase2_collapse import Complex
from phase2_e07 import FRACTIONS
from phase2_scale import scale_axis, scale_support
from phase2_scores import scores
from phase2_suite import SPEC


class WithinGroup(Complex):
    def __init__(self, model, groups):
        super().__init__(model)
        self.groups = groups

    def link_ok(self, u, v):
        return self.groups[u] == self.groups[v] and super().link_ok(u, v)


def signals(surface, model, directory):
    balls = np.column_stack((model[0],model[-1]))
    clouds, axes = {}, []
    for res in SPEC["sat_resolutions"]:
        for scale in SPEC["sat_scale"]:
            cloud, pitch, _ = scale_axis(model,surface,res,scale)
            clouds[res,scale] = cloud
            if res == SPEC["score_resolution"] and scale > 1:
                axes.append((cloud,pitch))
    values = scores(surface,model,balls,scale_support(balls,axes),SPEC)
    np.savez_compressed(directory/"scores.npz", **values)
    return values, clouds


def contract(folder, model, groups, key, score):
    state = WithinGroup(model,groups)
    for level in SPEC["retained_fractions"]:
        state.reduce(score,int(np.ceil(len(score)*level)))
        file = folder/f"{key}-{level}.ma"
        state.save(file)
        yield key, str(level), file, level == .5
    np.save(folder/(key+"-moves.npy"), np.asarray(state.moves,dtype=int).reshape(-1,2))


def prune(folder, groups, branches, original):
    candidates = [b for b in branches if np.ptp(groups[b["vertices"]]) == 0]
    for cutoff in FRACTIONS:
        removed, _ = removals(candidates,cutoff)
        path = folder/f"E07-{cutoff}.ma"
        write_reduced(original,path,removed)
        yield "E07", str(cutoff), path, cutoff == .05


def protect_interfaces(model, groups, cloud):
    points, triangles, edges, _, radii = model
    faces = triangles[np.ptp(groups[triangles],axis=1) != 0]
    lines = edges[np.ptp(groups[edges],axis=1) != 0]
    ids = np.unique(np.r_[faces.ravel(),lines.ravel()])
    balls = np.vstack((cloud, np.column_stack((points[ids], radii[ids]))))
    return balls, len(cloud)+np.searchsorted(ids,lines), len(cloud)+np.searchsorted(ids,faces)


def scale_outputs(folder, model, groups, clouds):
    for (resolution, scale), cloud in clouds.items():
        key = f"{resolution}-{scale}"
        path = folder/f"E10-{key}.ma"
        balls, edges, faces = protect_interfaces(model,groups,cloud)
        write_ma(path,balls[:,:3],balls[:,3],edges,faces)
        yield "E10",key,path,(resolution,scale)==(144,1.25)


def outputs(folder, model, groups, signals_by_method, clouds, branches):
    yield from prune(folder,groups,branches,folder.parent/"original.ma")
    for key, values in signals_by_method.items():
        yield from contract(folder,model,groups,key,values)
    yield from scale_outputs(folder, model, groups, clouds)
