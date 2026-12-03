"""Reduce an extracted MATTopo sheet in its original coordinates with one relative tolerance."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from common import incidence, load_ma, write_ma
from sheet_fit import fit
from sheet_guard import SAMPLE_SPACING, qualifies, validate_input, validation, witnesses
from sheet_pages import prune
from sheet_reduce import retessellate, triangulate


def proposal(source, scale, spacing, labels=None):
    ids, removals = prune(source, scale, spacing)
    triangulated, vertices, faces, moves = triangulate(source, ids, scale, labels=labels)
    fitted, curves = fit(source, triangulated, scale)
    carried = labels[vertices] if labels is not None else None
    result, v, f, finish, curves = retessellate(fitted, curves, scale, carried)
    moves.extend((int(vertices[a]), int(vertices[b])) for a, b in finish)
    lineage = dict(source_vertices=vertices[v].tolist(), source_faces=faces[f].tolist(),
                   patch_retractions=removals, edge_contractions=moves, curves=curves)
    return result, lineage


def simplify(source, tolerance, diagonal, labels=None):
    validate_input(source, diagonal, tolerance)
    attempts = []
    openings = witnesses(source, diagonal, tolerance)
    for factor in np.exp2(-np.arange(9) / 2):
        result, lineage = proposal(source, tolerance * diagonal * factor, SAMPLE_SPACING * diagonal, labels)
        scores = validation(source, result, diagonal, openings)
        attempts.append(dict(scale=factor * tolerance, faces=len(result[1]), **scores))
        if qualifies(scores, tolerance):
            return result, dict(tolerance=tolerance, diagonal=diagonal, attempts=attempts, **lineage)
    raise ValueError(f"No proposal satisfied the original-sheet budget: {attempts}")


def save_result(path, model, record):
    xyz, faces, free, _, radii = model
    edges = np.vstack((incidence(faces)[0], np.asarray(free, int).reshape(-1, 2)))
    write_ma(path, xyz, radii, edges, faces)
    path.with_suffix(".json").write_text(json.dumps(record, allow_nan=False), encoding="utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--tolerance", type=float, default=.05, help="Fraction of the reference diagonal")
    parser.add_argument("--diagonal", type=float, help="Bone bounding-box diagonal; default is the input sheet diagonal")
    args = parser.parse_args()
    if args.source.resolve() in (args.output.resolve(), args.output.with_suffix(".json").resolve()) or args.output.suffix.lower() != ".ma":
        parser.error("Choose a separate .ma output file.")
    model = load_ma(args.source)
    diagonal = np.linalg.norm(np.ptp(model[0], axis=0)) if args.diagonal is None else args.diagonal
    result, record = simplify(model, args.tolerance, float(diagonal))
    save_result(args.output, result, dict(source_sha256=hashlib.sha256(args.source.read_bytes()).hexdigest(), **record))
    print(json.dumps(record["attempts"][-1]))


if __name__ == "__main__":
    main()
