"""Validate complete contraction proposals and replay collisions with local locks."""
import numpy as np
from guidance import mesh
from intersections import intersection_report
from phase2_collapse import Complex
from phase2_suite import measurement
from render import load_ma


class GuardedComplex(Complex):
    def __init__(self, model, protected):
        super().__init__(model)
        self.locked = protected | {v for u in protected for v in self.neighbors[u]}

    def embedding_ok(self, u, v):
        return u not in self.locked and v not in self.locked and super().embedding_ok(u,v)


def candidate(model, score, protected, fraction, path):
    state = GuardedComplex(model,protected)
    for level in (.75,.5):
        if level>=fraction:
            state.reduce(score,int(np.ceil(len(score)*level)))
    state.save(path)
    return state


def collision_locks(state, result, report):
    live = np.array(sorted(state.live))
    face_ids = np.asarray(report["examples"],int).ravel()
    locked = set(live[result[1][face_ids].ravel()].tolist())
    for removed,survivor in reversed(state.moves):
        if survivor in locked:
            locked.add(removed)
    return locked


def acceptable(metric, tunnels):
    if metric["topology"]["betti_z2"] != [1,int(tunnels),0]:
        return False
    if not tunnels:
        return True
    return all(m["solid_voxel_betti"]==m["reference_voxel_betti"]==[1,1,0] and
               (m["projected_hole"] or {}).get("reference_opening_covered",0)>=.95 for m in metric["measurements"])


def trial(model, score, protected, level, path, log):
    state = candidate(model,score,protected,level,path)
    reduced = load_ma(path)
    cross = intersection_report(mesh(reduced[0],reduced[1]))
    row = dict(requested=level,vertices=len(reduced[0]),crossings=cross["pair_count"],locked=len(state.locked))
    log.append(row)
    if cross["pair_count"]:
        protected.update(collision_locks(state,reduced,cross))
        return False
    return True


def guarded(model, score, anchors, source, path, homology, tunnels, minimum=.5):
    log = []
    for level in (v for v in (.5,.75,1.) if v>=minimum):
        protected = set(anchors)
        for _ in range(6 if level<1 else 1):
            if not trial(model,score,protected,level,path,log):
                continue
            metric = measurement(source,path,homology)
            log[-1]["valid_topology_and_openings"] = acceptable(metric,tunnels)
            if log[-1]["valid_topology_and_openings"]:
                return dict(measurement=metric,attempts=log)
            break
    raise ValueError(f"No valid proposal including the original connectivity: {log}")
