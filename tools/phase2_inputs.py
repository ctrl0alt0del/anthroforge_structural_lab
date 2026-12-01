"""Prepare independent perturbation extractions in the measured Windows/WSL lab."""
import argparse
import subprocess
from pathlib import Path
import numpy as np
import trimesh

from inventory import hash_file
from phase0 import load, mesh, save, write_json
from phase1_cgal_results import assignment
from phase1_extract import signed_distance, write_ma
from phase1_frames import check, export, frame
from phase1_tetrahedra import convert

DATA = Path("benchmarks/phase0-v2/meshes")
CGAL = "/opt/aflab/cgal-build/aflab_cgal"
TOPO = "/opt/aflab/MATTopo/build/bin/MATTOPO"


def control_surface(ridge):
    sphere = trimesh.creation.icosphere(subdivisions=4)
    x, y, z = sphere.vertices.T
    lift = .075*np.exp(-(.48*x/.32)**8 - .5*(.29*y/.024)**2)*np.maximum(z, 0)**2
    points = np.column_stack((.48*x, .29*y, .045*z + .05*x*x + ridge*lift))
    return mesh(points, sphere.faces)


def inputs(root):
    for variant, raised in (("smooth", False), ("ridge", True)):
        path = root/"surfaces"/(variant+".obj")
        path.parent.mkdir(parents=True, exist_ok=True)
        save(control_surface(raised), path)
        yield "plate_control", variant, path
    for name in ("branch","bent_plate","rib","femur","ring","curved_tube","pelvis","scapula"):
        for variant in ("bump_small","bump_large"):
            yield name, variant, DATA/name/(variant+".obj")


def wsl(*args, **options):
    return subprocess.run(["wsl","-d","AFStructuralLab","--",*map(str,args)], check=True, **options)


def graph(source, dest):
    dest.mkdir(parents=True)
    with (dest/"stdout.log").open("wb") as out, (dest/"stderr.log").open("wb") as err:
        wsl("/usr/bin/time","-v","-o",(dest/"resources.txt").as_posix(),CGAL,
            source.as_posix(),dest.as_posix(), stdout=out, stderr=err)
    surface = load(source)
    coords = np.loadtxt(dest/"centres.xyz", ndmin=2)
    edges = np.loadtxt(dest/"edges.txt", dtype=int, ndmin=2).reshape(-1,2)
    assignment(dest/"source.map", len(surface.vertices), len(coords))
    write_ma(dest/"result.ma", coords, np.maximum(-signed_distance(surface)(coords),0), edges, [])


def medial(source, dest, work, scratch):
    tet = work/"tet"/dest.name/"quality.msh"
    convert(source, tet)
    wsl("bash","experiments/phase1/run_topo.sh",dest.name,TOPO,scratch,work.as_posix(),tet.as_posix())
    surface = load(source)
    offset, scale, scaled = frame("mattopo", dest, surface)
    error = check(surface, load(scaled), offset, scale)
    params = dict(offset=offset.tolist(), scale=float(scale), boundary_error_max=error)
    export("mattopo",dest,"raw","mat_raw_*.ma",params)
    export("mattopo",dest,"processed","mat_quality_*.ma",params)


def extract_one(name, variant, source, method, work, scratch):
    dest = work/method/name
    row = dict(name=name,variant=variant,method=method,surface=source.as_posix(),sha256=hash_file(source)[0])
    try:
        if method == "cgal":
            graph(source, dest)
        else:
            medial(source, dest, work, scratch+"/"+variant)
    except (ValueError, subprocess.CalledProcessError, OSError) as exc:
        row["failure"] = str(exc)
    return row


def prepare(root, matched):
    root.mkdir(parents=True, exist_ok=False)
    scratch = wsl("mktemp","-d","/tmp/aflab-p2-XXXXXX",capture_output=True,text=True).stdout.strip()
    names = ("branch","bent_plate","rib","curved_tube","pelvis")
    sources = ((n,"matched",DATA/n/"baseline.obj") for n in names) if matched else inputs(root)
    outcomes = []
    for name, variant, source in sources:
        for method in (("mattopo",) if matched else ("cgal","mattopo")):
            row = extract_one(name, variant, source, method, root/variant, scratch)
            outcomes.append(row)
            write_json(root/"index.json", outcomes)
            print(name,variant,method,row.get("failure","ok"),flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--matched", action="store_true", help="Re-extract the five historical MATTopo baselines for paired controls")
    args = parser.parse_args()
    prepare(args.output,args.matched)
