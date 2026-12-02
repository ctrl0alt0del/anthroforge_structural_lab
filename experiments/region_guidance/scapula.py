"""Test whether CGAL patch boundaries improve the existing scapula wall pairing."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/phase4"))
from inputs import crossed
from dimensional_regions import load_classified_surface, manifest
from sheets import corner_pairs, facing_faces


def measurements(surface, candidates, regions):
    kept, skin, shifts = corner_pairs(surface, regions, candidates)
    vertices, faces = np.unique(surface.faces[kept], return_inverse=True)
    coverage = surface.area_faces[kept].sum() / surface.area_faces[candidates].sum()
    crossings = crossed((skin + shifts)[vertices], faces.reshape(-1, 3)) if len(kept) else None
    return dict(paired_faces=len(kept), facing_coverage=float(coverage), middle_crossings=crossings)


def compare():
    info = next(row for row in manifest() if row["specimen"] == "scapula")
    surface, (dims, ids, patches, _, _) = load_classified_surface(info)
    if not (np.all(dims == 2) and np.unique(ids).size == 1):
        raise ValueError("The recorded whole-scapula sheet is required for this comparison")
    candidates = facing_faces(surface, np.arange(len(ids)))
    return dict(surface_sha256=info["surface_sha256"], patches=int(np.unique(patches).size),
                candidate_faces=len(candidates), whole_sheet=measurements(surface, candidates, ids),
                same_patch=measurements(surface, candidates, patches))


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
