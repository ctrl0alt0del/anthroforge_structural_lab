"""Publish verified editable meshes, measurement records and a linked atlas comparison."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import numpy as np
from common import BONES, ROOT, load_ma
from atlas_images import camera_settings
from detail_run import STORE, write_json
from enclosing_publish import write_member
from seam_study import camera
from sheet_benchmark import CASES, previous, read_source
from sheet_report import display, render_page


def hip_locations(bone, old, marks, row):
    sites = {}
    for site in marks["sites"]:
        points = old[0][site["path"]]
        pad = .018 * np.linalg.norm(bone.extents)
        corners = [k + shift for k in points for shift in np.array(list(np.ndindex(2, 2, 2))) * 2 * pad - pad]
        sites[site["name"]] = dict(bounds=np.array(corners).tolist(), **row["marked_sites"][site["name"]])
    return sites


def viewer_bone(name, model, row):
    digest, bone, raw = read_source(name)
    if digest != row["source_sha256"]:
        raise ValueError("The atlas source changed.")
    axes = np.linalg.svd(raw[0] - raw[0].mean(axis=0), full_matrices=False)[2].T
    entry = dict(scores=row, center=raw[0].mean(axis=0).tolist(), meshes=dict(raw=display(raw), current=display(model)))
    if name in BONES:
        old, _ = previous(name)
        entry["meshes"]["previous"] = display(old)
        axes = camera_settings(bone, name)[0]
        if name == "pelvis":
            marks = json.loads((STORE / "hip-seam-sites.json").read_text())
            entry["sites"] = hip_locations(bone, old, marks, row)
            axes = camera(axes, marks["screenshot_camera_radians"])
    return dict(**entry, axes=axes.tolist())


def package(archive, work, name):
    path = work / (name + ".ma")
    row = json.loads((work / (name + "-scores.json")).read_text())
    if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
        raise ValueError("The measured and packaged medial sheets differ.")
    for suffix in (".ma", ".json"):
        write_member(archive, name + "/sheet" + suffix, path.with_suffix(suffix).read_bytes())
    return viewer_bone(name, load_ma(path), row)


def publish(work):
    with TemporaryDirectory(dir=STORE) as folder:
        stage = Path(folder)
        with ZipFile(stage / "current-sheet.zip", "w") as archive:
            bones = {n: package(archive, work, n) for n in CASES}
        write_json(stage / "current-sheet.json", dict(tolerance=.05, cases={n:b["scores"] for n,b in bones.items()}))
        payload = json.dumps(dict(bones=bones), allow_nan=False, separators=(",", ":"))
        render_page("current_report.html", "current_view.js", payload, stage / "current-sheet.html")
        for suffix in (".zip", ".json"):
            (stage / ("current-sheet" + suffix)).replace(STORE / ("current-sheet" + suffix))
        (stage / "current-sheet.html").replace(ROOT / "docs/current-sheet.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    publish(parser.parse_args().work)
