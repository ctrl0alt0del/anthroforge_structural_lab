"""Publish original, cleanup, fairing and reconstruction stages with reproducible curve controls."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, Path as Member
import numpy as np
from common import BONES, ROOT, case, load_ma, incidence
from atlas_images import camera_settings
from enclosing_publish import write_member
from rim_graph import chain_graph, runs
from rim_islands import small_groups
from sheet_report import display, encoded, render_page


def visible(model):
    v, f = model[:2]
    edges, _, degree = incidence(f)
    chosen = small_groups(v, f)
    vertices = np.concatenate(list(chosen.values())) if chosen else np.empty(0, int)
    mask = np.isin(edges, vertices).all(axis=1)
    return dict(**display(model), smallrim=encoded(edges[mask & (degree == 1)], "<u2"), smallj=encoded(edges[mask & (degree > 2)], "<u2"))


def paths_and_patches(root):
    v, _, _, _, r = load_ma(root / "net.ma")
    with np.load(root / "mapping.npz") as m:
        loops = np.split(m["chart_boundaries"], m["chart_boundary_offsets"][1:-1])
        controls = set(m["shared_controls"].tolist())
        locked = m["restored_charts"].tolist()
    records = []
    for path, owners in runs(chain_graph(loops)):
        kind = {1: "rim", 2: "chart interface"}.get(len(owners), "junction")
        records.append(dict(kind=kind, patches=list(owners), points=[int(i) for i in path if i in controls]))
    used = np.array(sorted(controls))
    return dict(index_space="net.ma vertex index", vertex_ids=used.tolist(), xyz=v[used].tolist(), radii=r[used].tolist(),
                curves=records, patch_loops=[[int(i) for i in loop if i in controls] for loop in loops], restored_charts=locked)


def check_artifact(source, repeat):
    content = source.read_bytes()
    if content != repeat.read_bytes():
        raise ValueError(f"Replay mismatch at {source.name}")
    return content


def publish_row(archive, work, name, row, meshes):
    level = str(row["setting"])
    folder = Path(name) / level
    for file in ("trim.ma", "angular.ma", "net.ma", "fit.ma", "sheet.ma", "mapping.npz"):
        member = folder / file
        content = check_artifact(work / "primary" / member, work / "replay" / member)
        if file == "sheet.ma" and hashlib.sha256(content).hexdigest() != row["sha256"]:
            raise ValueError("Measured sheet hash mismatch")
        write_member(archive, member.as_posix(), content)
        if file.endswith(".ma"):
            meshes[level + "/" + file] = visible(load_ma(work / "primary" / member))
    net = paths_and_patches(work / "primary" / folder)
    write_member(archive, (folder / "curves.json").as_posix(), json.dumps(net, allow_nan=False).encode())


def specimen(work, name, archive, previous, baselines):
    path = Path(name) / "scores.json"
    summary = json.loads(check_artifact(work / "primary" / path, work / "replay" / path))
    info, bone, source, _, _ = case(name)
    if info["medial_sha256"] != summary["source_sha256"]:
        raise ValueError("The source sheet fingerprint changed")
    meshes = {"original": visible(source), "previous": visible(previous)}
    for row in summary["rows"]:
        publish_row(archive, work, name, row, meshes)
    axes, _, _ = camera_settings(bone, name)
    meta = dict(axes=axes.tolist(), diagonal=float(np.linalg.norm(bone.extents)), center=source[0].mean(axis=0).tolist(), previous=baselines)
    return summary, dict(**summary, **meta, meshes=meshes)


def publish(work):
    folder = ROOT / "benchmarks/phase3-1"
    previous = json.loads((folder / "enclosure.json").read_text())["bones"]
    summaries, viewer = {}, {}
    with ZipFile(folder / "rim-network.zip", "w") as archive, ZipFile(folder / "enclosure.zip") as base:
        for name in BONES:
            earlier = next(r for r in previous[name]["rows"] if r["kind"] == "Quadric" and r["level"] == .02)
            model = load_ma(Member(base, name + "/" + earlier["file"]))
            summaries[name], viewer[name] = specimen(work, name, archive, model, earlier)
    manifest = dict(bones=summaries, replayed_candidates=sum(len(x["rows"]) for x in summaries.values()))
    (folder / "rim-network.json").write_text(json.dumps(manifest, allow_nan=False, indent=2) + "\n")
    payload = json.dumps(dict(bones=viewer), allow_nan=False, separators=(",", ":"))
    render_page("rim_report.html", "rim_view.js", payload, ROOT / "docs/rim-network.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    publish(parser.parse_args().work)
