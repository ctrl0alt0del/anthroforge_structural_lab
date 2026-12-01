"""Publish the E07 measurements, endpoint checks and replayable derived meshes."""
import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

from cgal_loft.guide import chains
from inventory import hash_file
from phase2_e07 import BENCHMARKS, cases, read_json
from render import load_ma


def table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def complexity(record, level):
    geometry = record["geometry"][level["file"]]
    topology = geometry["topology"]
    return dict(specimen=record["specimen"], method=record["method"], variant=record["variant"],
                cutoff=level["fraction"], candidates=len(record["branches"]), branches_removed=level["branches_removed"],
                vertices_removed=level["vertices_removed"], vertices=topology["vertices"], edges=topology["edges"],
                faces=topology["faces"], medial_betti=json.dumps(topology["betti_z2"]))


def fidelity_rows(record, level):
    for metrics in record["geometry"][level["file"]]["measurements"]:
        opening = metrics["projected_hole"]
        yield dict(**complexity(record, level), resolution=metrics["resolution"], iou=metrics["iou"],
                   chord_relative_p95=metrics["chord_relative_error_p95"], surface_p95=metrics.get("p95"),
                   occupied=metrics["occupied"], solid_betti=json.dumps(metrics["solid_voxel_betti"]),
                   opening_coverage=opening["reference_opening_covered"] if opening else None)


def tips(path):
    points, _, edges, _, _ = load_ma(path)
    return points[sorted(chains(edges)[1])]


def endpoint_rows(record, folder):
    generating = tips(BENCHMARKS/"phase0-v2/synthetic_source/branch.ma")
    frame = read_json(Path(record["input"]["reference"]).with_suffix(".json"))
    transform = np.array(frame["transform_original_to_variant"])
    reference = generating @ transform[:3,:3].T + transform[:3,3]
    for level in record["levels"]:
        extracted = tips(folder/level["file"])
        distance = cdist(reference, extracted)/record["reference_diagonal"]
        source, matched = linear_sum_assignment(distance)
        for tip, match in zip(source, matched):
            yield dict(variant=record["variant"], cutoff=level["fraction"], extracted_tips=len(extracted),
                       generating_tip=int(tip), distance_per_diagonal=distance[tip,match])


def draw_graph(ax, folder, record):
    points, _, edges, _, _ = load_ma(folder/"original.ma")
    _, axes = np.linalg.eigh(np.cov(points.T))
    view = points @ axes[:, -1:-3:-1]
    ax.add_collection(LineCollection(view[edges], colors="#33697b", linewidths=1.6))
    removed = [b["vertices"] for b in record["branches"] if b["fraction"] <= .1]
    for path in removed:
        ax.plot(*view[path].T, color="#ce592d", linewidth=2)
    ax.autoscale()
    ax.set_aspect("equal", adjustable="datalim")
    ax.axis("off")


def draw_tradeoff(ax, record):
    levels = record["levels"]
    values = [record["geometry"][level["file"]] for level in levels]
    x = [100*level["vertices_removed"]/values[0]["topology"]["vertices"] for level in levels]
    y = [100*g["measurements"][-1]["iou"] for g in values]
    ax.plot(x, y, "o-", color="#33697b", markersize=5)
    ax.scatter(x[-1], y[-1], c="#ce592d", zorder=3)
    ax.set(xlabel="Vertices removed (%)", ylabel="Volume overlap (%)")
    ax.grid(alpha=.22)
    ax.spines[["top", "right"]].set_visible(False)


def figure(run, output):
    fig, axes = plt.subplots(2, 2, figsize=(8.6, 6.8), layout="constrained")
    for row, name in enumerate(["femur", "scapula"]):
        folder = run/f"{name}-cgal-baseline"
        record = read_json(folder/"record.json")
        draw_graph(axes[row,0], folder, record)
        draw_tradeoff(axes[row,1], record)
        axes[row,0].set_title(f"{name.capitalize()} CGAL graph")
        axes[row,1].set_title(f"{name.capitalize()} threshold sweep")
    fig.suptitle("Branches removed at 10% of the input diagonal", fontsize=16)
    fig.supxlabel("Orange shows removed branches and the 10% setting. Each graph uses its own PCA view.", fontsize=9)
    fig.savefig(output, dpi=160)
    plt.close(fig)


def audit(folder, record):
    original = record["geometry"]["original.ma"]["topology"]
    for level in record["levels"]:
        item = record["geometry"][level["file"]]
        topo = item["topology"]
        if hash_file(folder/level["file"])[0] != item["sha256"]:
            raise ValueError(f"Modified geometry in {folder}")
        if topo["betti_z2"] != original["betti_z2"] or topo["faces"] != original["faces"]:
            raise ValueError(f"Pruning changed sheet faces or abstract topology in {folder}")
        for count in ("vertices", "edges"):
            if original[count]-topo[count] != level["vertices_removed"]:
                raise ValueError(f"Pendant chain removal mismatch in {folder}")


def archive_case(archive, folder):
    record = read_json(folder/"record.json")
    audit(folder, record)
    for path in [folder/"record.json", *sorted(folder.glob("pruned-*.ma"))]:
        archive.write(path, path.relative_to(folder.parent).as_posix())
    return record


def build_report(run, output):
    rows, matches = [], []
    with ZipFile(output/"results.zip", "w", ZIP_DEFLATED) as archive:
        archive.write(run/"run.json", "run.json")
        for name, method, variant in cases():
            folder = run/"-".join((name, method, variant))
            record = archive_case(archive, folder)
            rows.extend(row for level in record["levels"] for row in fidelity_rows(record, level))
            if name == "branch" and method == "cgal":
                matches.extend(endpoint_rows(record, folder))
    table(output/"summary.csv", rows)
    table(output/"branch-tips.csv", matches)
    figure(run, output/"branch-length.png")


def publish(run, output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as scratch:
        staged = Path(scratch)
        build_report(run, staged)
        for path in staged.iterdir():
            path.replace(output/path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    publish(args.run, args.output)
