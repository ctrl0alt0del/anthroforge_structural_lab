"""Look up the original classified faces touched by a proposed feature removal."""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from model import CASES_BY_ID, specimen

sys.path.append(str(Path(__file__).resolve().parents[1] / "phase3"))
from dimensional_regions import classification, manifest


@lru_cache(maxsize=8)
def face_map(key, source_hash):
    name, variant = CASES_BY_ID[key]
    if variant != "baseline":
        return None
    info = next(row for row in manifest() if row["specimen"] == name)
    dimensions, ids, patches, _, _ = classification(info, specimen(key).surface, source_hash)
    return dimensions, ids, patches


def selection_context(key, source_hash, selected):
    fields = face_map(key, source_hash)
    if fields is None:
        return None
    dimension, ids, patches = (field[selected] for field in fields)
    regions, first = np.unique(ids, return_index=True)
    return dict(regions=[dict(id=int(i), dimension=int(d)) for i, d in zip(regions, dimension[first])],
                patches=[int(patch) for patch in np.unique(patches)])
