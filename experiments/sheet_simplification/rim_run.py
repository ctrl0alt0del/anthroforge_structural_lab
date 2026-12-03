"""Benchmark curve-network cleanup and source-guided patch filling against the original MATTopo sheet."""
import argparse
import json
from pathlib import Path
import numpy as np
from common import BONES, case, load_ma, save
from atlas_images import camera_settings
from enclosing_run import measurements, angle_footprints
from rim_fins import prune_fins
from rim_islands import repair
from rim_fair import smooth
from rim_graph import coarsen, reduce_fill
from rim_prune import peel, network_stats
from rim_rebuild import restore
from rim_audit import curve_stats

LEVELS = (.01, .015, .02, .035, .05)


def compact(model, faces):
    v, f, _, _, r = model
    ids, index = np.unique(f[faces], return_inverse=True)
    return v[ids], index.reshape(-1, 3), r[ids]


def trim_faces(model, scale):
    all_faces = np.arange(len(model[1]))
    fins = prune_fins(model, all_faces, scale)
    v, f, r = compact(model, fins)
    pages = peel((v, f, [], [], r), scale)
    ids = fins[pages]
    ids = prune_fins(model, ids, scale)
    return ids, dict(fins_first=len(all_faces) - len(fins), page_faces=len(fins) - len(pages), fins_last=len(pages) - len(ids))


def clean(root, model, scale, diag):
    v, _, _, _, r = model
    repaired, initial = repair(model, scale)
    corrected = v, repaired, [], [], r
    ids, stats = trim_faces(corrected, scale)
    save(root / "trim.ma", *compact(corrected, ids))
    refs = coarsen(root / "net.ma", corrected, ids, scale)
    net = load_ma(root / "net.ma")
    updated, remaining = repair(net, scale)
    final, remap = np.unique(updated, return_inverse=True)
    tri = remap.reshape(-1, 3)
    save(root / "angular.ma", net[0][final], tri, net[-1][final])
    points, fair = smooth(net[0][final], tri, scale, diag)
    save(root / "net.ma", points, tri, net[-1][final])
    return repaired[ids], refs[final], dict(**stats, original_islands=initial, coarse_islands=remaining, fair=fair)


def reconstruct(root, model, d, scale):
    ids, refs, stats = clean(root, model, d * scale, d)
    net = load_ma(root / "net.ma")
    x, f, r, line, fit = restore(net, d * scale * .4, d * scale * .5, d)
    save(root / "fit.ma", x, f, r)
    xyz, faces, rad, out = reduce_fill(x, f, r, d * scale * .4)
    save(root / "sheet.ma", xyz, faces, rad)
    np.savez_compressed(root / "mapping.npz", **line, trim_faces=ids, net_vertices=refs, output_from_fill=out)
    return dict(**stats, **fit, patch_fill_faces=len(f))


def trial(root, model, d, scale, axes, raw):
    root.mkdir(parents=True, exist_ok=True)
    changes = reconstruct(root, model, d, scale)
    m = load_ma(root / "sheet.ma")
    trim = load_ma(root / "trim.ma")
    net = load_ma(root / "net.ma")
    return dict(setting=scale, stage=changes, trim=stats(trim, d), network=stats(net, d), final=stats(m, d),
                **measurements(root / "sheet.ma", model, axes, raw, d))


def stats(model, d):
    return dict(**network_stats(*model[:2]), **curve_stats(*model[:2], d), faces=len(model[1]))


def run(work, name):
    info, bone, model, _, _ = case(name)
    axes = camera_settings(bone, name)[0]
    d = np.linalg.norm(bone.extents)
    raw = angle_footprints(model, axes)
    rows = []
    for level in LEVELS:
        row = trial(work / name / str(level), model, d, level, axes, raw)
        rows.append(row)
        print(name, level, row["triangles"], row["source_distance"], row["extra_distance"], row["radius"], row["views"][0], flush=True)
    record = dict(source_sha256=info["medial_sha256"], source=stats(model, d), original_faces=len(model[1]), rows=rows)
    (work / name / "scores.json").write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("specimen", choices=BONES)
    opt = parser.parse_args()
    run(opt.work, opt.specimen)
