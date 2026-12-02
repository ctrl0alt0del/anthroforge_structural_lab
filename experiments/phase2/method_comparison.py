"""Compare all seven methods on matched feature probes and common reconstruction grids."""
import argparse
import csv
from pathlib import Path

import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from illustrations import (
    INK, LABELS, PAPER, lattice, load, method_model, plt, read_json, save, solid_mask, verify_overlap,
)
from phase2_gates import layer_samples, observed

COLORS = LinearSegmentedColormap.from_list("represented", ["#efd4ad", "#aecfc3", "#096459"])
FEATURES = (("femur", "bump_small", "Femur bump"), ("plate_control", "ridge", "Plate ridge"))


def feature_pair(root, controls, name, variant):
    rows = {r["experiment"]: r for r in controls if r["variant_case"] == [name, "mattopo", variant]}
    folders = [root / "-".join(rows["E07"][key]) for key in ("base_case", "variant_case")]
    surfaces = [load(Path(read_json(folder / "record.json")["reference"])) for folder in folders]
    return folders, layer_samples(*surfaces), rows


def projected_bins(points):
    centered = points - points.mean(axis=0)
    _, _, axes = np.linalg.svd(centered, full_matrices=False)
    xy = centered @ axes[:2].T
    if axes[0, 0] < 0:
        xy[:, 0] *= -1
    counts, x, y = np.histogram2d(*xy.T, bins=(24, 12))
    return xy, (x, y), counts


def probe_map(folders, points, method, rows):
    base, raised = [observed(folder, method, points)[0] for folder in folders]
    positive = ~base & raised
    expected = rows["E07"]["raw_positive"] if method == "original" else rows[method]["final_positive"]
    if positive.mean() != expected:
        raise ValueError(f"Probe replay disagrees with the archived fraction for {folders[1]} {method}")
    return positive


def draw_cells(axis, bins, positive):
    xy, edges, counts = bins
    hits = np.histogram2d(*xy[positive].T, bins=edges)[0]
    fractions = np.divide(hits, counts, out=np.full_like(counts, np.nan), where=counts > 0)
    axis.imshow(fractions.T, origin="lower", aspect="auto", cmap=COLORS, vmin=0, vmax=1, interpolation="nearest")
    axis.set(xticks=[], yticks=[], facecolor=PAPER)
    for spine in axis.spines.values():
        spine.set_visible(False)


def draw_feature(axes, feature_index, pair, title):
    folders, points, rows = pair
    bins = projected_bins(points)
    for i, (method, name) in enumerate(LABELS.items()):
        axis = axes[(i // 4) * 2 + feature_index, i % 4]
        positive = probe_map(folders, points, method, rows)
        draw_cells(axis, bins, positive)
        method_name = name if method == "original" else f"{method}  {name}"
        heading = (method_name + "\n") if feature_index == 0 else ""
        axis.set_title(f"{heading}{positive.mean():.1%}", color=INK, fontsize=10, linespacing=1.65)
        if i % 4 == 0:
            axis.set_ylabel(title, color=INK, rotation=0, ha="right", va="center", labelpad=9)


def feature_maps(root, output):
    controls = read_json(output / "gates.json")["controls"]
    fig, axes = plt.subplots(4, 4, figsize=(10.8, 6.8), facecolor=PAPER)
    for index, (name, variant, title) in enumerate(FEATURES):
        draw_feature(axes, index, feature_pair(root, controls, name, variant), title)
    fig.subplots_adjust(left=.116, right=.984, bottom=.16, top=.91, hspace=.86, wspace=.16)
    bar = fig.add_axes([.34, .077, .39, .018])
    legend = fig.colorbar(plt.cm.ScalarMappable(cmap=COLORS), cax=bar, orientation="horizontal")
    legend.set_ticks([0, .5, 1], labels=["0%", "50%", "100%"])
    legend.set_label("Share of sampled added material still represented", fontsize=10)
    save(fig, output / "seven-method-features.png")


def overlap_row(folder):
    record = read_json(folder / "record.json")
    models = {key: method_model(folder, key) for key in LABELS}
    coordinates = np.vstack([m[0] for m in models.values()])
    radii = np.concatenate([m[-1] for m in models.values()])
    frame = lattice(load(Path(record["reference"])), coordinates, radii)
    reference = frame[-1]
    row = {"specimen": record["case"][0]}
    for key, model in models.items():
        solid = solid_mask(model, frame)
        fraction = (solid & reference).sum() / (solid | reference).sum()
        verify_overlap(folder, key, fraction)
        row[key] = fraction
    return row


def write_overlaps(root, output):
    names = sorted(read_json(output / "gates.json")["baselines"])
    rows = [overlap_row(root / f"{name}-mattopo-baseline") for name in names]
    with (output / "method-overlap-216.csv").open("w", newline="", encoding="utf8") as file:
        writer = csv.DictWriter(file, fieldnames=["specimen", *LABELS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    feature_maps(args.run, args.output)
    write_overlaps(args.run, args.output)
