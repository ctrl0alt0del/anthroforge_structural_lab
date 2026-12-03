"""Publish matched excursion measurements and native editable geometry into the detail atlas."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from common import BONES, ROOT, checked_ma
from detail_run import STORE, write_json
from turn_view_data import FIT, shape_data


def attach_result(bone, results, name, archive, previous):
    source = next(r for r in bone["rows"] if r["key"] == FIT)
    rounded = next(r for r in bone["turns"] if r["stage"] == "rounded")
    if (results["source_sha256"],results["rounded_sha256"]) != (source["sha256"],rounded["sha256"]):
        raise ValueError("Bump study and comparison have different reference sheets")
    row = results["rows"][0]
    model = checked_ma(archive,name+"/bumps.ma",row["sha256"])
    recipe = json.loads(archive.read(name+"/bumps.json"))
    original = json.loads(previous.read(name+"/selected.json"))
    bone["meshes"]["turn/bumps"] = shape_data(model,recipe,bone["meshes"][FIT]["traces"],original["strokes"])
    bone["bumps"] = dict(row=row,events=results["events"],scan_count=len(results["rescan"]))


def attach_bumps(viewer, folder, previous_folder):
    results = json.loads((folder/"bump-fit.json").read_text())["bones"]
    with ZipFile(folder/"bump-fit.zip") as archive, ZipFile(previous_folder/"turn-fit.zip") as previous:
        for name,bone in viewer.items():
            attach_result(bone,results[name],name,archive,previous)


def publish(work):
    from turn_publish import package_bone, previous_bones
    from detail_publish import render_detail
    with TemporaryDirectory(dir=STORE) as temp:
        staged = Path(temp)
        with ZipFile(staged/"bump-fit.zip","w") as archive:
            results = {name:package_bone(archive,work,name) for name in BONES}
        write_json(staged/"bump-fit.json",dict(bones=results,threshold=.0025,allowance=.015))
        render_detail(previous_bones(),staged/"detail-cleanup.html",STORE,staged)
        for file in ("bump-fit.zip","bump-fit.json"):
            (staged/file).replace(STORE/file)
        (staged/"detail-cleanup.html").replace(ROOT/"docs/detail-cleanup.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    publish(parser.parse_args().work)
