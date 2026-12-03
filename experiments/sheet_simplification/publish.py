"""Publish the experiment matrix, lossless models and a self-contained comparison."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import numpy as np
from common import BONES, COMPARISONS, LEVELS, ROOT, case, incidence, load_ma
from archive import write_rows
from atlas_images import camera_settings

HERE = Path(__file__).parent


def encoded(a, dtype):
    return base64.b64encode(np.ascontiguousarray(a,dtype=dtype).tobytes()).decode()


def display(model):
    v,f,_,_,_ = model
    if len(v)>65535:
        raise ValueError("The atlas index type cannot hold this mesh")
    e,_,n = incidence(f)
    return dict(v=encoded(v,"<f4"),f=encoded(f,"<u2"),rim=encoded(e[n==1],"<u2"),j=encoded(e[n>2],"<u2"))


def append_row(path,row,archive):
    content = path.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    member = row["specimen"]+"/"+path.name
    archive.writestr(ZipInfo(member),content,compress_type=ZIP_DEFLATED,compresslevel=8)
    detail = json.loads(path.with_suffix(".json").read_text()) if row["level"] else {}
    return dict(**row,sha256=digest,member=member,details=detail)


def pack_bone(work,name,archive,rows):
    info,bone,original,_,_ = case(name)
    summaries = json.loads((work/name/"metrics.json").read_text())
    expected = {(m,t) for m in COMPARISONS for t in LEVELS}
    if {(r["method"],r["level"]) for r in summaries if r["level"]}!=expected:
        raise ValueError("Incomplete experiment matrix")
    meshes = {}
    for row in summaries:
        path = work/name/row["file"]
        rows.append(append_row(path,row,archive))
        meshes[row["file"]] = display(load_ma(path))
    axes,_,_ = camera_settings(bone,name)
    return dict(meshes=meshes,axes=axes.tolist(),center=original[0].mean(0).tolist(),source=info["medial_sha256"])


def csv_row(row):
    output = {**row,"failures":" | ".join(row["failures"]),"abstract_betti":json.dumps(row["abstract_betti"])}
    output["details"] = json.dumps(row["details"],sort_keys=True)
    return output


def replay_summary(work):
    members = [Path(b)/f"{m}-{i}.ma" for b in BONES for m in COMPARISONS for i in range(len(LEVELS))]
    different = [p.as_posix() for p in members if (work/p).read_bytes()!=(work/"replay"/p).read_bytes()]
    return dict(candidates=len(members),byte_identical=len(members)-len(different),different=different)


def publish(work,out,page):
    out.mkdir(parents=True,exist_ok=True)
    rows = []
    with ZipFile(out/"geometry.zip","w",ZIP_DEFLATED,compresslevel=8) as archive:
        bones = {name:pack_bone(work,name,archive,rows) for name in BONES}
    manifest = dict(levels=LEVELS,spacing=.0025,sources={k:v["source"] for k,v in bones.items()},
                    replay=replay_summary(work),controls=json.loads((work/"controls.json").read_text()),rows=rows)
    write_rows(out,"matrix.csv",[csv_row(r) for r in rows])
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n",encoding="utf8")
    payload = json.dumps(dict(bones=bones,**manifest),separators=(",",":"),allow_nan=False)
    html = (HERE/"report.html").read_text(encoding="utf8").replace("/*DATA*/",payload)
    page.write_text(html.replace("/*VIEWER*/",(HERE/"viewer.js").read_text(encoding="utf8")),encoding="utf8")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    args = parser.parse_args()
    publish(args.work,ROOT/"benchmarks/phase3-1",ROOT/"docs/phase3-1.html")
