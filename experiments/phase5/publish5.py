"""Verify the independent fits, preserve editable parameters and generate the illustrated report."""
import argparse
import base64
import gzip
import hashlib
from html import escape
import json
from pathlib import Path
from importlib.metadata import version
from study5 import OUT, ROOT, study
from archive import write_rows
from fit_figure import figure
from calibration import bent_plate

NAMES = {"rib":"Right fifth rib","femur":"Right femur","scapula":"Right scapula","pelvis":"Right hip bone"}
KINDS = ["Compact", "Sweep", "Sheet"]


def load_replay(first, replay, name):
    filename = name+".json.gz"
    a,b = [gzip.decompress((p/filename).read_bytes()) for p in (first,replay)]
    if a != b:
        raise ValueError("Independent parameters or measurements differ on "+name)
    (OUT/filename).write_bytes((first/filename).read_bytes())
    return json.loads(a)


def measurement(name,r,i,a):
    fields = {k:v for k,v in a.items() if k not in ("primitive","baseline","edit","opening")}
    checks = {label+"_"+k:v for label in ("baseline","edit") for k,v in a.get(label,{}).items()}
    hole = a.get("opening") or {}
    return dict(specimen=name,region=r["region"],dimension=r["dimension"],selected=i==r["selected"],
                **fields,**checks,opening_coverage=hole.get("reference_opening_covered"))


def percent(x):
    return "—" if x is None else f"{100*x:.2f}%"


def failure(a):
    if "error" in a:
        return a["error"]
    reasons = []
    for label,key in (("skin error","max_error"),("interface","interface_max"),("medial position","position_error"),("radius","radius_error")):
        if (a.get(key) or 0)>.05:
            reasons.append(label)
    for stage in ("baseline","edit"):
        b = a[stage]
        if b["components"]!=1 or b["euler"]!=a["expected_euler"] or not (b["watertight"] and b["winding"]):
            reasons.append(stage+" topology")
        if b["crossings"] or b["medial_crossings"] or b["collapsed_faces"]:
            reasons.append(stage+" triangle defects")
    if a.get("opening_ok") is False: reasons.append("opening retention")
    return ", ".join(reasons)


def row_html(a, selected):
    counts = a.get("baseline",{})
    status = "Selected" if selected else "Pass" if a.get("passed") else failure(a)
    values = [a["family"],a.get("parameters","—"),percent(a.get("max_error")),percent(a.get("iou")),
              counts.get("medial_crossings") if counts.get("medial_crossings") is not None else "—",counts.get("crossings","—"),status]
    return "<tr>"+"".join("<td>"+escape(str(v))+"</td>" for v in values)+"</tr>"


def region_html(name,r):
    title = f'<h3>{KINDS[r["dimension"]]} · region {r["region"]}</h3>'
    if r["preview"] is None:
        return title+"<p>"+escape(r["candidates"][0]["error"])+"</p>"
    a = r["candidates"][r["preview"]]
    png = base64.b64encode(figure(name,r,study(name))).decode()
    caption = ("Selected fit" if r["selected"] is not None else "Closest sampled fit · failed screen")+" · "+a["family"]
    image = f'<figure><img src="data:image/png;base64,{png}" alt="Reference, fitted primitive with controls, and edited primitive"><figcaption>{caption}</figcaption></figure>'
    rows = "".join(row_html(a,i==r["selected"]) for i,a in enumerate(r["candidates"]))
    headings = ["Candidate","Parameters","Max error","Volume IoU","Medial crossings","Skin crossings","Screen"]
    thead = "".join(f"<th>{h}</th>" for h in headings)
    return title+image+f'<div class="scroll"><table><thead><tr>{thead}</tr></thead><tbody>{rows}</tbody></table></div>'


def bone_section(name, result):
    pieces = "".join(region_html(name,r) for r in result["regions"])
    seam = "".join(f'<p>Attachment between regions {i["regions"]} · {i["status"]}. Maximum projected separation {percent(i.get("max_gap"))}.</p>' for i in result["interfaces"])
    return f'<section id="{name}"><h2>{NAMES[name]}</h2><a href="http://127.0.0.1:63372/?phase=fit&amp;specimen={name}">Edit this specimen →</a>{pieces}{seam}</section>'


def publish(first,replay):
    OUT.mkdir(parents=True,exist_ok=True)
    cases = {name:load_replay(first,replay,name) for name in NAMES}
    matrix = [measurement(n,r,i,a) for n,d in cases.items() for r in d["regions"] for i,a in enumerate(r["candidates"])]
    write_rows(OUT,"matrix.csv",matrix)
    hashes = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [OUT/"matrix.csv",*(OUT/(n+".json.gz") for n in NAMES)]}
    packages = {k:version(k) for k in ("scipy","numpy","vtk","trimesh","libigl","matplotlib")}
    manifest = dict(replay="Identical uncompressed parameters and measurements on all four specimens",packages=packages,files=hashes,bent_plate=bent_plate())
    (OUT/"verification.json").write_bytes((json.dumps(manifest,indent=2)+"\n").encode())
    template = Path(__file__).with_name("report.html").read_text(encoding="utf8")
    page = template.replace("<!--RESULTS-->","".join(bone_section(n,d) for n,d in cases.items()))
    (ROOT/"docs/phase5-results.html").write_bytes(page.encode())


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first",type=Path)
    parser.add_argument("replay",type=Path)
    args=parser.parse_args()
    publish(args.first,args.replay)
