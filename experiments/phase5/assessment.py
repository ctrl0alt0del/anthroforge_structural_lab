"""Compare evaluated primitives with the frozen source skin and the active medial input."""
import numpy as np
from common import closest, incidence, interpolate
from inputs import crossed
from phase0 import mesh, samples
from parameters import edited, geometry, handles, parameter_count
from lab_data import common_frame
from medial_volume import reference_mask
from phase1_fidelity import opening, thickness_errors
from plates import collapsed


def directed(a, b, diagonal):
    cloud = samples(a, 4096, np.random.default_rng(530))
    probe = np.vstack((cloud, a.vertices[np.unique(a.faces)]))
    distances = np.sqrt(closest(probe, b.vertices, b.faces)[0])/diagonal
    return float(np.quantile(distances[:len(cloud)], .95)), float(distances.max())


def body_checks(body):
    return dict(crossings=crossed(body.vertices,body.faces), watertight=bool(body.is_watertight),
                winding=bool(body.is_winding_consistent), components=int(body.body_count), euler=int(body.euler_number))


def interface_error(target, body, diagonal):
    edges, _, counts = incidence(target.faces)
    ids = np.unique(edges[counts == 1])
    if not len(ids):
        return None
    return float(np.sqrt(closest(target.vertices[ids], body.vertices, body.faces)[0]).max()/diagonal)


def embedding(body, medial):
    checks = body_checks(body)
    checks["medial_crossings"] = crossed(*medial[:2]) if medial is not None else None
    checks["collapsed_faces"] = int(len(collapsed(*medial[:2]))) if medial is not None else 0
    return checks


def intact(checks, euler):
    return (checks["watertight"] and checks["winding"] and checks["components"] == 1 and checks["euler"] == euler
            and checks["crossings"] == 0 and not checks["medial_crossings"] and not checks["collapsed_faces"])


def test_handle(p):
    points, roles = handles(p)
    preferred = np.flatnonzero(np.array(roles) == "Interior")
    choices = preferred if len(preferred) else np.arange(len(roles))
    return int(choices[np.linalg.norm(points[choices] - points.mean(0),axis=1).argmin()])


def shape_errors(target, body, diagonal):
    forward, backward = directed(target, body, diagonal), directed(body, target, diagonal)
    return dict(source_p95=forward[0], fit_p95=backward[0], max_error=max(forward[1],backward[1]),
                interface_max=interface_error(target,body,diagonal))


def medial_errors(medial, reference, diagonal):
    if medial is None:
        return {}
    if not np.array_equal(medial[1],reference[1]):
        pairs = [field_error(a,b) for a,b in ((medial,reference),(reference,medial))]
        return dict(position_error=max(p[0] for p in pairs)/diagonal, radius_error=max(p[1] for p in pairs)/diagonal)
    return dict(position_error=float(np.linalg.norm(medial[0]-reference[0],axis=1).max()/diagonal),
                radius_error=float(np.max(abs(medial[-1]-reference[-1]))/diagonal))


def field_error(a, b):
    tri = a[1]
    coords = np.vstack((a[0],a[0][tri].mean(axis=1)))
    radii = np.r_[a[-1],a[-1][tri].mean(axis=1)]
    distance, estimate = interpolate(coords,*b[:2],b[-1])
    return float(distance.max()),float(abs(estimate-radii).max())


def volume_scores(source, original, body, medial, target):
    if medial is None:
        return {}
    _, basis, _, origin, pitch, shape = common_frame(source, {"original":original, "fit":medial})
    a,b = [reference_mask(mesh(s.vertices@basis,s.faces),origin,pitch,shape) for s in (target,body)]
    hole = opening(a,b)
    errors = np.concatenate([thickness_errors(a,b,i) for i in range(3)])
    significant = hole and hole["reference_pixels"] >= np.pi*(.025*np.linalg.norm(source.extents)/pitch)**2
    return dict(iou=float((a & b).sum()/(a | b).sum()), chord_p95=float(np.quantile(errors,.95)),
                opening=hole, opening_ok=bool(not significant or hole["reference_opening_covered"]>=.8))


def evaluate(p, source, original, target, reference):
    diagonal = float(np.linalg.norm(source.extents))
    body, medial = geometry(p, source, original)
    nominal = embedding(body, medial)
    euler = int(target.euler_number) if target.is_watertight else 2
    scores = dict(**shape_errors(target,body,diagonal), **medial_errors(medial,reference,diagonal))
    scores.update(volume_scores(source,original,body,medial,target))
    index = test_handle(p)
    changed = edited(p, index, 1., 110., diagonal)
    other, changed_medial = geometry(changed,source,original)
    after = embedding(other, changed_medial)
    valid = intact(nominal,euler) and intact(after,euler) and scores.get("opening_ok",True)
    errors = [scores.get(k) or 0. for k in ("max_error","interface_max","position_error","radius_error")]
    return dict(**scores, baseline=nominal, edit=after, edit_handle=index, expected_euler=euler,
                parameters=parameter_count(p), passed=bool(valid and max(errors)<=.05))
