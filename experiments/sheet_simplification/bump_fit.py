"""Pull each complete excursion toward the chord between its two fixed shoulders."""
import numpy as np
from detail_curves import arclength
from rim_fair import offenders
from rim_graph import deviation
from turn_controls import binding, regular_controls


def targets(points, ids, use_projection):
    path = points[ids]
    arc = arclength(path)
    t = arc / arc[-1]
    chord = path[-1]-path[0]
    if use_projection:
        projected = np.clip((path-path[0]) @ chord / (chord @ chord), 0, 1)
        t = .9*np.maximum.accumulate(projected) + .1*t
    return path[0] + t[:,None]*chord


def displacement(points, ids, fields, controls, project):
    ends, t = fields
    movable = [i for i in ids[1:-1] if i in controls]
    mask = np.isin(ids,movable)
    delta = np.zeros_like(points)
    delta[movable] = (targets(points,ids,project)-points[ids])[mask]
    return delta[ends[:,0]]*(1-t[:,None]) + delta[ends[:,1]]*t[:,None]


def admissible(points, ref, original, faces, allowance):
    if np.linalg.norm(points-ref,axis=1).max() > allowance+1e-13:
        return "1.5% position allowance"
    if compressed(points,original,faces):
        return "local triangle compression"
    if len(offenders(ref,points,faces)) or len(offenders(original,points,faces)):
        return "sheet fold or intersection"
    return ""


def compressed(points, original, faces):
    initial, trial = original[faces], points[faces]
    old = np.cross(initial[:,1]-initial[:,0], initial[:,2]-initial[:,0])
    new = np.cross(trial[:,1]-trial[:,0], trial[:,2]-trial[:,0])
    return np.any((old*new).sum(axis=1) < .10*(old*old).sum(axis=1))


def position_cap(points, delta, ref, limit):
    active = np.linalg.norm(delta,axis=1) > 1e-14
    if not active.any():
        return 1.
    v, u = delta[active], (points-ref)[active]
    a, b = (v*v).sum(axis=1), (u*v).sum(axis=1)
    c = (u*u).sum(axis=1) - (limit+1e-14)**2
    roots = (-b + np.sqrt(np.maximum(0,b*b-a*c))) / a
    return float(np.clip(roots.min(),0,1))


def feasible_fraction(points, delta, context):
    upper = position_cap(points,delta,context[0],context[-1])
    reason = admissible(points+upper*delta,*context)
    if not reason:
        return upper, "1.5% position allowance" if upper < 1-1e-9 else ""
    lower = 0.
    for _ in range(14):
        middle = (lower+upper)*.5
        if admissible(points+middle*delta,*context):
            upper = middle
        else:
            lower = middle
    return lower, reason


def trial(points, ids, delta, context):
    fraction, limit = feasible_fraction(points,delta,context)
    proposed = points + fraction*delta
    return float(deviation(proposed,ids).max()), proposed, limit


def refine(points, target, ids, context, setup):
    fields, controls, _ = setup
    ends, t = fields
    interior = sorted(set(ids[1:-1]) & controls, key=lambda v:(-np.linalg.norm(target[v]-points[v]),v))
    for v in interior:
        influence = (ends[:,0] == v)*(1-t) + (ends[:,1] == v)*t
        delta = influence[:,None]*(target[v]-points[v])
        height, candidate, _ = trial(points,ids,delta,context)
        if height <= deviation(points,ids).max()+1e-13:
            points = candidate
    return points


def approach(points, ids, delta, context, setup):
    _, proposed, limit = trial(points,ids,delta,context)
    if limit:
        proposed = refine(proposed,points+delta,ids,context,setup)
    return float(deviation(proposed,ids).max()), proposed, limit


def replace_bump(points, event, context, setup):
    fields, controls, movable = setup
    ids = np.asarray(event["path"])
    if not movable[ids[1:-1]].all():
        return points, "shared attachment"
    moves = [displacement(points,ids,fields,controls,projection) for projection in (True, False)]
    options = [approach(points,ids,delta,context,setup) for delta in moves]
    height, proposed, limit = min(options,key=lambda x:x[0])
    if height >= deviation(points,ids).max()-1e-10:
        return points, limit or "no height reduction"
    return proposed, limit


def fit(accepted, reference, records, events, diagonal):
    points, faces = accepted[:2]
    controls = {v for c in records for v in c["controls"]}
    setup = binding(len(points),records), controls, regular_controls(points,faces)
    context = reference[0], points, faces, .015*diagonal
    result = points.copy()
    for event in events:
        result, event["limit"] = replace_bump(result,event,context,setup)
    return result
