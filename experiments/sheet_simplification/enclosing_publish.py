"""Archive full precision geometry, provenance and the standalone Phase 3.1 enclosure viewer."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from common import BONES, ROOT, LEVELS, case, incidence, load_ma
from sheet_report import display, render_page
from atlas_images import camera_settings


def pack(work,name,archive,baseline):
    base = work/name
    summary = json.loads((base/"metrics.json").read_text())
    info,bone,model,_,_ = case(name)
    if summary["source_sha256"]!=info["medial_sha256"]:
        raise ValueError("Source hash mismatch")
    summary.update(betti=baseline["abstract_betti"],original_junctions=int((incidence(model[1])[-1]>2).sum()))
    meshes = {"Original.ma":display(model)}
    for row in summary["rows"]:
        source = base/row["file"]
        archive_model(archive,name,source,row)
        meshes[source.name]=display(load_ma(source))
    axes,_,_ = camera_settings(bone,name)
    return summary,dict(**summary,meshes=meshes,axes=axes.tolist(),center=model[0].mean(axis=0).tolist())


def archive_model(archive,name,source,row):
    payload = source.read_bytes()
    if hashlib.sha256(payload).hexdigest()!=row["sha256"]:
        raise ValueError("Candidate changed after measurement")
    write_member(archive,name+"/"+source.name,payload)
    if row["kind"]=="SourceCover":
        attribution = source.with_suffix(".npz")
        write_member(archive,name+"/"+attribution.name,attribution.read_bytes())


def write_member(archive,name,data):
    archive.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED,compresslevel=8)


def replay(work,summary):
    checked = 0
    for name,result in summary.items():
        repeat = json.loads((work/"replay"/name/"metrics.json").read_text())
        if repeat["rows"]!=result["rows"]:
            raise ValueError("Measurements or geometry hashes changed on replay: "+name)
        for source in (work/name).glob("SourceCover-*.npz"):
            if source.read_bytes()!=(work/"replay"/name/source.name).read_bytes():
                raise ValueError("Source-face correspondence changed on replay")
        checked += sum(r["kind"]!="Combined" for r in result["rows"])
    return dict(new_geometries_and_measurements_identical=checked)


def publish(work):
    folder = ROOT/"benchmarks/phase3-1"
    strict = json.loads((folder/"manifest.json").read_text())
    summary,viewer = {},{}
    with ZipFile(folder/"enclosure.zip","w") as archive:
        for name in BONES:
            baseline = next(r for r in strict["rows"] if r["specimen"]==name and r["method"]=="Original")
            summary[name],viewer[name] = pack(work,name,archive,baseline)
    report = dict(levels=LEVELS,view_order=["broad","edge-on A","edge-on B"],replay=replay(work,summary),bones=summary)
    (folder/"enclosure.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    payload=json.dumps(dict(bones=viewer),separators=(",",":"),allow_nan=False)
    render_page("enclosing_report.html","enclosing_view.js",payload,ROOT/"docs/sheet-enclosure.html")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    publish(parser.parse_args().work)
