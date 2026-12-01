"""One-pass length pruning of terminal free branches on a medial complex."""
import numpy as np

from cgal_loft.guide import arclength, chains
from render import load_ma


def terminal_branches(medial, diagonal):
    if not np.isfinite(diagonal) or diagonal <= 0:
        raise ValueError("Expected a positive reference diagonal")
    points, faces, free_edges, _, _ = load_ma(medial)
    sheet = set(faces.ravel())
    paths, leaves = chains(free_edges, stops=sheet)
    tips = leaves - sheet
    branches = []
    for path in paths:
        if (path[0] in tips) == (path[-1] in tips):
            continue
        oriented = path if path[0] in tips else path[::-1]
        length = float(arclength(points[oriented])[-1])
        branches.append(dict(vertices=oriented, length=length, fraction=length/diagonal))
    return branches


def removals(branches, fraction):
    if not np.isfinite(fraction) or fraction < 0:
        raise ValueError("Expected a nonnegative length fraction")
    chosen = [b for b in branches if fraction > 0 and b["fraction"] <= fraction]
    vertices = sorted(v for branch in chosen for v in branch["vertices"][:-1])
    return vertices, len(chosen)


def remap_record(line, indices):
    tag, *fields = line.split()
    ids = [indices[int(v)] for v in fields]
    if min(ids) >= 0:
        return tag + " " + " ".join(map(str, ids))
    if tag == "f":
        raise ValueError("Attempted to remove a sheet vertex")
    return None


def write_reduced(source, target, removed):
    rows = source.read_text(encoding="utf-8").splitlines()
    nv, ne, nf = map(int, rows[0].split())
    keep = np.ones(nv, dtype=bool)
    keep[removed] = False
    indices = np.where(keep, np.cumsum(keep)-1, -1)
    vertices = [row for retained, row in zip(keep, rows[1:1+nv]) if retained]
    edges = [remap_record(row, indices) for row in rows[1+nv:1+nv+ne]]
    edges = [row for row in edges if row is not None]
    faces = [remap_record(row, indices) for row in rows[1+nv+ne:]]
    header = f"{len(vertices)} {len(edges)} {nf}"
    target.write_bytes(("\n".join([header, *vertices, *edges, *faces]) + "\n").encode())
