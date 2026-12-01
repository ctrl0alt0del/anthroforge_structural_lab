"""Rebuild stored profile lofts without rereading or cutting the source surface."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
import trimesh
from cgal_loft.loft import groups, solids


def read_model(path, configuration):
    if path.suffix.lower() == ".zip":
        with ZipFile(path) as archive:
            return json.loads(archive.read(configuration+".json"))
    return json.loads(path.read_text(encoding="utf8"))


def edit_ring(model, scale, group_id=None, station=None):
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("Scale must be finite and positive")
    parts = groups(model)
    selected = max(range(len(parts)), key=lambda i: len(parts[i]["sections"])) if group_id is None else group_id
    sections = parts[selected]["sections"]
    index = len(sections)//2 if station is None else station
    sections[index]["uv"] = (np.array(sections[index]["uv"])*scale).tolist()
    return selected, index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profiles", type=Path)
    parser.add_argument("output", type=Path, help="OBJ of capped branches in benchmark coordinates")
    parser.add_argument("--configuration", default="24x32")
    parser.add_argument("--scale", type=float, default=1.)
    parser.add_argument("--group", type=int)
    parser.add_argument("--station", type=int)
    args = parser.parse_args()
    model = read_model(args.profiles, args.configuration)
    if args.scale != 1.:
        print("Changed group and station", edit_ring(model, args.scale, args.group, args.station))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    trimesh.util.concatenate(solids(model)).export(args.output)


if __name__ == "__main__":
    main()
