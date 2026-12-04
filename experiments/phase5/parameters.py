"""Evaluate explicit primitive parameters and apply one local editable handle."""
from copy import deepcopy
import numpy as np
from plates import plate_model
from solids import compact_body, sweep_body
from lab_data import common_frame, outward
from medial_volume import surface_from_medial


def handles(p):
    if p["kind"] == "plate":
        return np.array(p["controls"])[:,:3], p["roles"]
    if p["kind"] == "sweep":
        return np.array([r["center"] for r in p["rings"]]), ["Station"]*len(p["rings"])
    points = np.array(p["center"]) + np.asarray(p["basis"]).T * np.asarray(p["axes"])[:, None]
    return points, ["Principal axis"]*3


def parameter_count(p):
    if p["kind"] == "plate":
        return 4*len(p["controls"])
    if p["kind"] == "compact":
        return 9 + (2 if p["family"] == "Superellipsoid" else 0)
    return sum(6 + (2 if "widths" in r else 2*len(r["profile"])) for r in p["rings"])


def plate_frame(p, index):
    if "normal" in p:
        controls = np.asarray(p["controls"])[:,:3]
        return np.array(p["normal"]), controls[1]-controls[0]
    xyz, faces, *_ = plate_model(p)
    site = p["input_vertices"][index]
    near = faces[np.any(faces == site, axis=1)]
    if not len(near):
        raise ValueError("This handle has no supporting plate face.")
    tri = xyz[near]
    normal = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
    face = np.argmax(np.linalg.norm(normal, axis=1))
    v = normal[face]
    return v / max(np.linalg.norm(v), 1e-14), tri[face,1]-tri[face,0]


def edit_plate(p, index, shift, factor, direction):
    handle = p["controls"][index]
    normal, edge = plate_frame(p,index)
    tangent = edge - normal*(edge@normal)
    tangent /= max(np.linalg.norm(tangent),1e-14)
    axis = {"normal":normal, "along":tangent, "across":np.cross(normal,tangent)}[direction]
    handle[:3] = (np.array(handle[:3]) + shift*axis).tolist()
    handle[3] *= factor


def edit_sweep(p, index, shift, factor):
    ring = p["rings"][index]
    ring["center"] = (np.array(ring["center"]) + shift*np.array(ring["axes"][1])).tolist()
    if "widths" in ring:
        ring["widths"][0] *= factor
    else:
        ring["profile"] = (np.array(ring["profile"]) * [factor,1.]).tolist()


def edited(p, index, offset, scale, diagonal, direction="normal"):
    validate_handle(p, index, offset, scale)
    if direction not in (("normal","along","across") if p["kind"]=="plate" else ("normal",)):
        raise ValueError("Unknown control direction for this primitive.")
    output, shift, factor = deepcopy(p), diagonal*offset/100, scale/100
    if p["kind"] == "plate":
        edit_plate(output, index, shift, factor, direction)
    elif p["kind"] == "sweep":
        edit_sweep(output, index, shift, factor)
    else:
        output["center"] = (np.array(p["center"]) + shift*np.array(p["basis"])[:,index]).tolist()
        output["axes"][index] *= factor
    return output


def validate_handle(p, index, offset, scale):
    if type(index) is not int or not 0 <= index < len(handles(p)[1]):
        raise ValueError("Select an available primitive handle.")
    if any(type(x) not in (int,float) or not np.isfinite(x) for x in (offset,scale)):
        raise ValueError("Edit values must be finite numbers.")
    if not -5 <= offset <= 5 or not 70 <= scale <= 130:
        raise ValueError("Primitive edit exceeds the control range.")


def geometry(p, source, original):
    if p["kind"] == "plate":
        medial = plate_model(p)
        frame = common_frame(source, {"original":original, "fitted":medial})
        return outward(surface_from_medial(medial, frame)), medial
    body = compact_body(p) if p["kind"] == "compact" else sweep_body(p)
    return outward(body), None
