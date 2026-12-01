"""Map upstream exports to the source frame and independently validate the affine transform."""
from pathlib import Path
import argparse
import numpy as np
from scipy.spatial import cKDTree
from phase0 import load, write_json
from inventory import hash_file


def frame(method, folder, reference):
    if method == "mattopo":
        values = np.loadtxt(folder/"work/frame.txt")
        return values[:3], values[3], folder/"quality_sf.obj"
    scaled = folder/"out/input_scaled/input_scaled_baseline.ply"
    return reference.bounds.mean(axis=0), reference.extents.max()/10, scaled


def check(source, normalized, origin, scale):
    mapped = normalized.vertices*scale + origin
    forward = cKDTree(source.vertices).query(mapped)[0]
    reverse = cKDTree(mapped).query(source.vertices)[0]
    error = max(forward.max(), reverse.max())
    if error > 1e-5*np.linalg.norm(source.extents):
        raise ValueError(f"Coordinate transform exceeds tolerance: {error}")
    return float(error)


def convert_file(path, output, origin, scale):
    with path.open() as src, output.open("w") as dst:
        for row in src:
            if row.startswith("v "):
                ball = np.fromstring(row[2:],sep=" ")*scale
                if len(ball) != 4 or not np.isfinite(ball).all() or ball[3] < 0:
                    raise ValueError(f"Invalid sphere in {path}")
                ball[:3] += origin
                row = "v " + " ".join(f"{x:.17g}" for x in ball) + "\n"
            dst.write(row)


def export(method, folder, stage, pattern, params):
    candidates = sorted((folder/"out/mat").glob(pattern))
    if len(candidates) != 1:
        raise ValueError(f"Expected exactly one {pattern} in {folder}, found {len(candidates)}")
    dest = folder if stage == "processed" else folder.parent.parent/(method+"-raw")/folder.name
    dest.mkdir(parents=True, exist_ok=True)
    convert_file(candidates[0], dest/"result.ma", np.array(params["offset"]), params["scale"])
    write_json(dest/"alignment.json", dict(stage=stage, upstream=candidates[0].as_posix(),
               upstream_sha256=hash_file(candidates[0])[0], **params))


def align(method, folder, raw_only=False):
    surface = load(Path("benchmarks/phase0-v2/meshes")/folder.name/"baseline.obj")
    origin, scale, scaled = frame(method, folder, surface)
    error = check(surface, load(scaled), origin, scale)
    params = dict(offset=origin.tolist(), scale=float(scale), boundary_error_max=error)
    export(method, folder, "raw", "mat_raw_*.ma", params)
    if raw_only:
        return
    token = "quality" if method == "mattopo" else "processed"
    export(method, folder, "processed", f"mat_{token}_*.ma", params)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=["mattopo","matfp"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--raw-only", action="store_true", help="Align the raw export of a failed thinning run")
    args = parser.parse_args()
    align(args.method, args.folder, args.raw_only)
