"""Check local Phase 4 UV coordinates on the actual simplified medial triangles."""
import numpy as np
from scipy.sparse.linalg import ArpackNoConvergence
from trimesh.repair import fix_winding

from charts import aligned_error, boundary, disk_parts, parameterize, quality
from inputs import ROT, SHIFT, crossed
from phase0 import mesh
from sheets import edit_sheet

METHODS = ("uniform", "harmonic", "spectral")


def oriented_chart(vertices, source_faces):
    ids, inverse = np.unique(source_faces, return_inverse=True)
    patch = mesh(vertices[ids], inverse.reshape(-1, 3))
    fix_winding(patch)
    if not patch.is_winding_consistent:
        raise ValueError("Disk split left an inconsistent chart orientation")
    return patch


def mapping(patch, method):
    try:
        uv = parameterize(patch.vertices, patch.faces, method)
        moved = parameterize(patch.vertices @ ROT.T + SHIFT, patch.faces, method)
        if not np.isfinite(uv).all() or not np.isfinite(moved).all():
            raise ValueError("Nonfinite UV coordinates")
        metrics = quality(patch.vertices, patch.faces, uv)
        error = aligned_error(uv, moved)
        valid = not any(metrics[k] for k in ("flips", "collapsed", "overlaps")) and error < .001
        return dict(valid_uv=bool(valid), rigid_uv_error=error, **metrics)
    except (ValueError, np.linalg.LinAlgError, ArpackNoConvergence) as exc:
        return dict(valid_uv=False, error=str(exc))


def local_bend(vertices, faces, indices, patch):
    uv = parameterize(patch.vertices, patch.faces, "uniform")
    moved, _ = edit_sheet(patch.vertices, patch.faces, np.zeros_like(patch.vertices), uv)
    delta = moved - patch.vertices
    peak = float(np.linalg.norm(delta, axis=1).max())
    counts = []
    for sign in (1, -1):
        changed = vertices.copy()
        changed[indices] += sign * delta
        counts.append(crossed(changed, faces))
    interior = len(indices) - len(boundary(patch.faces))
    return dict(interior_vertices=interior, max_bend=peak, crossings_plus=counts[0], crossings_minus=counts[1],
                two_sided_bend=bool(peak > 1e-9 and not any(counts)))


def direct_charts(name, medial):
    vertices, faces = medial[:2]
    parts = list(disk_parts(vertices, faces, np.arange(len(faces))))
    if not np.array_equal(np.sort(np.concatenate(parts)), np.arange(len(faces))):
        raise ValueError("Direct charts must cover every input face exactly once")
    rows = []
    for i, indices in enumerate(parts):
        patch = oriented_chart(vertices, faces[indices])
        common = dict(specimen=name, chart=i, faces=len(indices), area=patch.area)
        for method in METHODS:
            score = mapping(patch, method)
            if method == "uniform" and score["valid_uv"]:
                score.update(local_bend(vertices, faces, np.unique(faces[indices]), patch))
            rows.append(dict(**common, method=method, **score))
    return rows
