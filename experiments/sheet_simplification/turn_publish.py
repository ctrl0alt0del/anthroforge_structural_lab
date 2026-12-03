"""Package independently replayed corner fits and rebuild the detail atlas from its published inputs."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from common import BONES, ROOT, checked_ma
from detail_publish import preview, render_detail
from detail_run import STORE, baseline, write_json
from enclosing_publish import write_member
from rim_publish import check_artifact


def package_bone(archive, work, name):
    first, second = [work / side / name for side in ("verified", "replay-verified")]
    scores = json.loads(check_artifact(first / "scores.json", second / "scores.json"))
    for row in scores["rows"]:
        stage = row["stage"]
        for suffix in (".ma", ".json"):
            file = stage + suffix
            content = check_artifact(first / file, second / file)
            if suffix == ".ma" and hashlib.sha256(content).hexdigest() != row["sha256"]:
                raise ValueError("Measured geometry and published geometry differ")
            write_member(archive, name + "/" + file, content)
    return scores


def previous_bones():
    stats = json.loads((STORE / "detail-cleanup.json").read_text())["bones"]
    with ZipFile(STORE / "detail-cleanup.zip") as archive:
        for name, bone in stats.items():
            source, digest = baseline(name)
            if digest != bone["source_sha256"]:
                raise ValueError("Changed island-study source")
            bone["meshes"] = {}
            for row in bone["rows"]:
                filename = name + "/" + row["key"]
                mesh = checked_ma(archive, filename+".ma", row["sha256"])
                lineage = json.loads(archive.read(filename+".json"))
                bone["meshes"][row["key"]] = preview(mesh, lineage, source)
    return stats


def publish(work):
    with TemporaryDirectory(dir=STORE) as temp:
        staged = Path(temp)
        with ZipFile(staged / "turn-fit.zip", "w") as archive:
            bones = {name: package_bone(archive, work, name) for name in BONES}
        write_json(staged / "turn-fit.json", dict(bones=bones, allowance=.015, island_diameter=.08, footprint="free"))
        render_detail(previous_bones(), staged / "detail-cleanup.html", staged)
        for file in ("turn-fit.zip", "turn-fit.json"):
            (staged / file).replace(STORE / file)
        (staged / "detail-cleanup.html").replace(ROOT / "docs/detail-cleanup.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    publish(parser.parse_args().work)
