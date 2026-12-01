"""Measure the union of capped profile lofts with the Phase 1 fidelity protocol."""
import numpy as np
from intersections import intersection_report
from medial_volume import reference_mask
from phase0 import mesh
from phase1_fidelity import grid, measure
from phase1_web.figures import principal_axes
from .loft import groups


def diagnostics(model, parts):
    sections = [s for g in groups(model) for s in g["sections"]]
    branches = model["branches"]
    return dict(branches=len(branches), lofts=len(parts), rings=len(sections),
                requested=sum(b["requested"] for b in branches), missing=sum(b["missing"] for b in branches),
                center_outside=sum(s["center_outside"] for s in sections),
                multiple_loops=sum(s["closed_loops"] > 1 for s in sections),
                rejected_contours=sum(s["discarded_open_or_degenerate"] for s in sections),
                open_parts=sum(not p.is_watertight for p in parts),
                inconsistent_winding=sum(not p.is_winding_consistent for p in parts),
                self_intersecting_pairs=[intersection_report(p)["pair_count"] for p in parts])


def occupancy(source, parts, resolution):
    basis = principal_axes(source)
    reference = mesh(source.vertices @ basis, source.faces)
    transformed = [mesh(p.vertices @ basis, p.faces) for p in parts]
    bounds = np.vstack([p.bounds for p in transformed])
    origin, pitch, shape = grid(reference, np.column_stack((bounds, np.zeros(len(bounds)))), resolution)
    mask = np.zeros(shape, bool)
    for part in transformed:
        mask |= reference_mask(part, origin, pitch, shape)
    return reference, basis, origin, pitch, mask


def measurement(source, parts, resolution):
    reference, _, origin, pitch, mask = occupancy(source, parts, resolution)
    return dict(resolution=resolution, pitch=pitch, **measure(reference, mask, origin, pitch))
