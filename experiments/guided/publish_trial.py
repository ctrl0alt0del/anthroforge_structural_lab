"""Build the operator trial using only the nine raised surfaces."""
import argparse
import json
import shutil
from pathlib import Path

from run import NAMES, hash_file, load, np, source

SITE = Path("runs/phase1-web-site/dist")
HERE = Path(__file__).parent


def specimen(name, dest):
    _,path = source(name,"auto")
    surface = load(path)
    points = surface.vertices-surface.vertices.mean(axis=0)
    _,basis = np.linalg.eigh(np.cov(points.T))
    points = points @ basis[:,::-1]
    points -= (points.max(axis=0)+points.min(axis=0))/2
    points /= np.linalg.norm(np.ptp(points,axis=0))
    url = name+".json"
    payload = dict(vertices=np.round(points,7).tolist(),faces=surface.faces.tolist())
    (dest/url).write_text(json.dumps(payload,separators=(",",":")),encoding="utf8")
    return dict(name=name,url=url,source_sha256=hash_file(path)[0],action="keep" if name=="plate_control" else "smooth")


def publish(site):
    dest = site/"guided-input"
    dest.mkdir(parents=True,exist_ok=True)
    rows = [specimen(name,dest) for name in NAMES]
    (dest/"index.json").write_text(json.dumps(rows),encoding="utf8")
    shutil.copyfile(HERE/"trial.html",dest/"index.html")
    shutil.copyfile(HERE/"trial.js",dest/"trial.js")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--site",type=Path,default=SITE)
    publish(cli.parse_args().site)
