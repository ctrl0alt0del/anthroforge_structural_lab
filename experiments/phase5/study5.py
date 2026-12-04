"""Run the Phase 5 primitive dictionary against each connected dimensional region."""
import hashlib
import json
import sys
from functools import lru_cache
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"experiments/editor"))
import model  # Load the same upstream geometry paths as the editor.
from lab_sheet import current
from lab_data import study
from lab_feature import changed
from assessment import evaluate
from interfaces import interfaces
from phase0 import mesh
from plates import constrained_plate, plate_fit, radius_fit
from polygon_plate import polygon_fit
from solids import compact_fit, guide_sections, sweep_fit

OUT = ROOT/"benchmarks/phase5"
PLATES = (("Triangles",3,0.), ("Quadrilateral panels",4,.01), ("Polygon plates",8,.025),
          ("Trimmed spline · fine",None,.01), ("Trimmed spline · coarse",None,.035))


def candidate(family, make):
    try:
        return dict(primitive=dict(make(), family=family))
    except (ValueError, np.linalg.LinAlgError) as exc:
        return dict(family=family, error=str(exc))


def sheet_candidates(medial, diagonal, target):
    for n in (3,4,8):
        yield candidate(f"Single curved {n}-gon",lambda:polygon_fit(medial,n))
    for label, limit, fraction in PLATES:
        yield candidate(label, lambda: plate_fit(medial, limit, diagonal*fraction))
    constrained = candidate("Trimmed spline · crossing constraints", lambda: constrained_plate(medial, diagonal*.035))
    yield constrained
    if "primitive" in constrained:
        yield candidate("Trimmed spline · fitted radii", lambda: radius_fit(constrained["primitive"], target))
    else:
        yield dict(family="Trimmed spline · fitted radii", error="Base spline unavailable. "+constrained["error"])


def curve_candidates(info, source, model, fields, rid):
    if not len(model[2]):
        yield dict(family="CGAL / free-edge sweep", error="No free 1D guide in the routed extraction.")
        return
    try:
        sections = guide_sections(info, source, model, fields, rid)
    except ValueError as exc:
        yield dict(family="Profile sweep", error=str(exc))
        return
    for n in (4,8,16,32):
        for ellipse, title in ((True,"Ellipse"),(False,"8-point profile")):
            yield candidate(f"{title} sweep · {min(n,len(sections))} stations", lambda: sweep_fit(sections,n,ellipse))


def alternatives(dim, context, medial, rid, target):
    info, source, original, fields, _ = context
    if dim == 2:
        return sheet_candidates(medial, np.linalg.norm(source.extents), target)
    if dim == 1:
        return curve_candidates(info, source, original if medial is None else medial, fields, rid)
    ids = np.flatnonzero(fields["region"] == rid)
    return [candidate(label, lambda: compact_fit(source,ids,flex))
            for label,flex in (("Ellipsoid",False),("Superellipsoid",True))]


def measure(item, context, target, medial):
    if "primitive" not in item:
        return item
    p = item["primitive"]
    try:
        return dict(**item, family=p["family"], **evaluate(p, context[1], context[2], target, medial))
    except (ValueError, np.linalg.LinAlgError) as exc:
        return dict(family=p["family"], error=str(exc))


def region_result(rid, dim, context, medial, skin):
    _, surface, _, fields, _ = context
    ids = np.flatnonzero(fields["region"] == rid)
    target = skin if dim == 2 else mesh(surface.vertices, surface.faces[ids])
    rows = [measure(p,context,target,medial) for p in alternatives(dim,context,medial,rid,target)]
    passed = [i for i,r in enumerate(rows) if r.get("passed")]
    selected = min(passed, key=lambda i:(rows[i]["parameters"],rows[i]["max_error"])) if passed else None
    valid = [i for i,r in enumerate(rows) if "parameters" in r]
    preview = selected if selected is not None else min(valid,key=lambda i:rows[i]["max_error"], default=None)
    return dict(region=int(rid), dimension=int(dim), scope="whole skin" if dim==2 else "classified region",
                area=float(surface.area_faces[ids].sum()/surface.area), selected=selected, preview=preview, candidates=rows)


@lru_cache(maxsize=4)
def run(name, tolerance=.05, feature=None):
    ctx = study(name)
    info, _, _, fields, _ = ctx
    medial, sheet_hash = None, None
    if info["extractor"] == "mattopo":
        medial, native, _ = current(name, tolerance, feature)
        sheet_hash = hashlib.sha256(native).hexdigest()
    skin = changed(*feature)[0] if feature else ctx[1]
    regions = [region_result(r, int(fields["dimension"][fields["region"]==r][0]), ctx, medial, skin) for r in np.unique(fields["region"])]
    return dict(schema=1, specimen=name, reference=info["surface_sha256"], extraction=info["medial_sha256"],
                sheet=sheet_hash, tolerance=tolerance if medial is not None else None, regions=regions, interfaces=interfaces(ctx,regions))


if __name__ == "__main__":
    import argparse
    import gzip
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    cli.add_argument("name", choices=("rib","femur","scapula","pelvis"))
    args = cli.parse_args()
    result = run(args.name)
    args.out.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(result, allow_nan=False, separators=(",",":")).encode()
    (args.out/(args.name+".json.gz")).write_bytes(gzip.compress(payload,mtime=0))
    for r in result["regions"]:
        print(args.name,r["dimension"],r["selected"],[(c["family"], c.get("max_error",c.get("error"))) for c in r["candidates"]])
