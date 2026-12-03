"""Package byte-matched trials and render their linked side-by-side atlas."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import numpy as np
from common import ROOT, checked_ma
from detail_run import STORE, write_json
from seam_relax import guide
from seam_figure import draw_figure
from seam_study import load_study
from sheet_report import display, render_page
from turn_publish import package_bone


def stage_mesh(archive, row, base):
    key = "pelvis/"+row["stage"]
    model = checked_ma(archive,key+".ma",row["sha256"])
    recipe = json.loads(archive.read(key+".json"))
    ids = np.asarray(recipe["source_vertices"])
    points = base.copy()
    points[ids] = model[0]
    return display((points,ids[model[1]],[],[],None))


def viewer(scores, source, archive):
    xyz = source["base"][0]
    if scores["source_sha256"] != source["sha256"]:
        raise ValueError("Study source differs from the verified bump result")
    meshes = {r["stage"]:stage_mesh(archive,r,xyz) for r in scores["rows"]}
    sites = {s["name"]:dict(path=s["path"],guide=guide(xyz,s,np.linspace(0.,1.,81)).tolist())
             for s in scores["marks"]["sites"]}
    bone = dict(meshes=meshes,axes=scores["camera"],center=xyz.mean(axis=0).tolist(),sites=sites,
                rows=scores["rows"],flap=scores["flap"],diagonal=scores["diagonal"])
    return json.dumps(dict(bones=dict(pelvis=bone)),allow_nan=False,separators=(",",":"))


def publish(work):
    with TemporaryDirectory(dir=STORE) as temp:
        staged = Path(temp)
        with ZipFile(staged/"seam-relax.zip","w") as archive:
            scores = package_bone(archive,work,"pelvis")
        write_json(staged/"seam-relax.json",scores)
        source = load_study()
        with ZipFile(staged/"seam-relax.zip") as archive:
            payload = viewer(scores,source,archive)
            draw_figure(archive,scores,source,staged/"seam-relax.png")
        render_page("seam_report.html","seam_view.js",payload,staged/"seam-relax.html")
        for file in ("seam-relax.json","seam-relax.zip","seam-relax.png"):
            (staged/file).replace(STORE/file)
        (staged/"seam-relax.html").replace(ROOT/"docs/seam-relax.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    publish(parser.parse_args().work)
