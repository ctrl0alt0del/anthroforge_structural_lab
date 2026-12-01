"""Execute E08–E13, with the frozen protocol and independently archived inputs."""
import argparse
import shutil
import time
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np

from inventory import hash_file
from medial_volume import voxelize
from phase0 import load, write_json
from phase1_compare import compare
from phase1_fidelity import grid, measure
from phase2_collapse import Complex
from phase2_e07 import load_case, historical_metrics, read_json
from phase2_scale import scale_axis, scale_support
from phase2_scores import scores
from render import load_ma

SPEC = read_json(Path("experiments/phase2/protocol.json"))
LEVELS = SPEC["retained_fractions"]
GRIDS = SPEC["evaluation_resolutions"]


def source_for(key, folder, inputs):
    name, method, variant = key
    if variant == "baseline":
        return load_case(key, folder)
    rows = [r for r in read_json(inputs/"index.json") if (r["name"],r["method"],r["variant"]) == key]
    row, = rows
    reference = Path(row["surface"])
    if "failure" in row or hash_file(reference)[0] != row["sha256"]:
        raise ValueError(row)
    original = folder/"original.ma"
    shutil.copyfile(inputs/variant/method/name/"result.ma",original)
    return reference, original, row


def sat_measure(surface, model, balls, resolution, scale):
    input_balls = np.column_stack((model[0],model[-1]*scale))
    origin, pitch, shape = grid(surface,input_balls,resolution)
    scaled = balls.copy()
    scaled[:,:3] -= origin
    empty = np.empty((0,3),dtype=int)
    mask = voxelize(shape,scaled/pitch,empty,empty[:,:2],np.arange(len(balls)))
    result = measure(surface,mask,origin,pitch)
    return dict(resolution=resolution, scale=scale, balls=len(balls), **result)


def scales(surface, model, original, folder):
    axes, metrics, clouds = [], [], {}
    for resolution in SPEC["sat_resolutions"]:
        for scale in SPEC["sat_scale"]:
            balls, pitch, occupied = scale_axis(model,surface,resolution,scale)
            item = sat_measure(surface,model,balls,resolution,scale)
            metrics.append(dict(grown_voxels=occupied, **item))
            clouds[f"r{resolution}_s{scale}"] = balls
            if resolution == SPEC["score_resolution"] and scale > 1:
                axes.append((balls,pitch))
    np.savez_compressed(folder/"scale-axes.npz",**clouds)
    return scale_support(original,axes), metrics


def measurement(surface, path, homology, key=None):
    record = historical_metrics(surface,path,key) if key else None
    if record is None:
        record = compare(surface,path,GRIDS,homology)
    return dict(file=path.name, sha256=record["medial_sha256"],
                topology=record["topology"], measurements=record["measurements"])


def experiment(label, score, model, surface, folder, homology, levels):
    state, results = Complex(model), []
    for retain in LEVELS:
        target = max(1,int(np.ceil(len(score)*retain)))
        state.reduce(score,target)
        if retain not in levels:
            continue
        path = folder/f"{label}-{int(100*retain)}.ma"
        state.save(path)
        result = measurement(surface,path,homology)
        results.append(dict(retain=retain,target=target,**result))
        if retain == levels[-1]:
            break
    np.save(folder/(label+"-contractions.npy"),np.asarray(state.moves,dtype=np.int32).reshape(-1,2))
    return results


def replicate(model, score, folder, reported):
    state = Complex(model)
    half = next(r for r in reported if r["retain"] == SPEC["holdout_fraction"])
    for level in LEVELS:
        state.reduce(score,max(1,int(np.ceil(len(score)*level))))
        if level == SPEC["holdout_fraction"]:
            break
    tmp = folder/"repeat.ma"
    state.save(tmp)
    digest = hash_file(tmp)[0]
    tmp.unlink()
    if digest != half["sha256"]:
        raise ValueError(f"Nonrepeatable contraction in {folder}")
    return digest


def run_signals(key, folder, surface, model, homology):
    reference = load(surface)
    balls = np.column_stack((model[0],model[-1]))
    baseline = key[2] == "baseline"
    persistence, sat = scales(reference,model,balls,folder)
    values = scores(reference,model,balls,persistence,SPEC)
    np.savez_compressed(folder/"scores.npz",**values)
    levels = LEVELS if baseline else [SPEC["holdout_fraction"]]
    result = {k:experiment(k,values[k],model,surface,folder,homology,levels) for k in values}
    repeat = replicate(model,values["E13"],folder,result["E13"])
    return dict(E10=sat, experiments=result, contraction_schedule=LEVELS, repeated_E13_sha256=repeat)


def run(key, root, inputs, homology):
    folder = root/"-".join(key)
    if (folder/"record.json").is_file():
        return
    folder.mkdir(parents=True,exist_ok=True)
    start = time.perf_counter()
    surface, path, provenance = source_for(key,folder,inputs)
    original = measurement(surface,path,homology,key if key[2]=="baseline" else None)
    result = run_signals(key,folder,surface,load_ma(path),homology)
    record = dict(case=key,reference=surface.as_posix(),input=provenance,original=original,
                  seconds=time.perf_counter()-start,**result)
    write_json(folder/"record.tmp",record)
    (folder/"record.tmp").replace(folder/"record.json")
    print(folder.name,round(record["seconds"],1),flush=True)


def selected(group, inputs):
    if group == "baseline":
        names = sorted(p.name for p in Path("benchmarks/phase0-v2/meshes").iterdir() if p.is_dir())
        return [(n,m,"baseline") for n in names for m in ("cgal","mattopo")]
    return [(r["name"],r["method"],r["variant"]) for r in read_json(inputs/"index.json") if "failure" not in r]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("inputs", type=Path)
    cli.add_argument("group", choices=["baseline","controls"])
    cli.add_argument("--homology",type=Path,required=True)
    cli.add_argument("--jobs",type=int,default=2)
    args = cli.parse_args()
    worker = partial(run,root=args.output,inputs=args.inputs,homology=args.homology)
    with ProcessPoolExecutor(args.jobs) as pool:
        list(pool.map(worker,selected(args.group,args.inputs)))


if __name__ == "__main__":
    main()
