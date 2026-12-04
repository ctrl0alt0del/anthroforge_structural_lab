"""Build the self-contained Phase 1 web report from measured records and rendered figures."""
import argparse
import base64
import csv
import json
import shutil
from pathlib import Path
from zipfile import ZipFile
from loft_data import loft_data

HERE = Path(__file__).resolve().parent
BASE = Path("benchmarks/phase1-comparison")
GROUPS = ["baseline", "official", "sampling", "remesh", "repeat", "sensitivity"]
SOURCE = "https://github.com/ctrl0alt0del/anthroforge_structural_lab/blob/883272ada26408d99879eebc8f348bd1d83be80d/"
FIGURES = Path("runs/phase1-report-figures")


def records():
    rows = []
    for group in GROUPS:
        for path in sorted((BASE/group).glob("*.json")):
            row = json.loads(path.read_text(encoding="utf8"))
            rows.append(dict(group=group, path=path.as_posix(), **row))
    return rows


def stages():
    data = {}
    for path in sorted((BASE/"archives").glob("cgal-*.zip")):
        case = path.stem.removeprefix("cgal-")
        with ZipFile(path) as archive:
            data[case] = json.loads(archive.read(f"runs/phase1-official/cgal/{case}/analysis.json"))["stages"]
    return data


def media(hosted):
    if hosted:
        images = hosted/"images"
        images.mkdir(parents=True, exist_ok=True)
        for source in sorted(FIGURES.glob("*.webp")):
            shutil.copyfile(source, images/source.name)
        return {p.stem: "images/"+p.name for p in sorted(FIGURES.glob("*.webp"))}
    return {p.stem: base64.b64encode(p.read_bytes()).decode("ascii") for p in sorted(FIGURES.glob("*.webp"))}


def dataset(hosted):
    limits = json.loads(Path("benchmarks/phase0-v2/acceptance.json").read_text())["specimens"]
    gates = {k: v["phase1_provisional_targets"] for k, v in limits.items()}
    with (BASE/"summary.csv").open(newline="") as stream:
        summary = list(csv.DictReader(stream))
    return dict(records=records(), failures=json.loads((BASE/"failures.json").read_text()), gates=gates,
                stages=stages(), summary=summary, source=SOURCE, media=media(hosted), loft=loft_data(hosted))


def editor_entry(page,phase):
    link = '<a id="lab-workspace" href="http://127.0.0.1:63372/?phase='+phase+'">Open structural lab editor →</a>'
    bar = '<div style="padding:7px 4vw;background:#e5ede4;font:600 14px/1.5 system-ui">'+link+'</div>'
    script = """<script>document.getElementById("lab-workspace").addEventListener("click",function(){
const bone=document.querySelector("#bone,#specimen")?.value||new URLSearchParams(location.search).get("specimen");
const u=new URL(this.href);if(["scapula","pelvis","femur","rib"].includes(bone))u.searchParams.set("specimen",bone);
const method=document.getElementById("method")?.value;if(/^E(0[7-9]|1[0-3])$/.test(method)){u.searchParams.set("method",method);u.searchParams.set("mode","sweep");}
this.href=u.href;});</script>"""
    return page.replace("<body>","<body>"+bar,1).replace("</body>",script+"</body>",1)


def publish_reports(hosted):
    docs = Path("docs")
    routes = {"phase3-results.html": "phase2.html", "phase2-results.html": "phase3-unguided.html",
              "structural-simplification.html": "phase3.html", "phase4-results.html": "phase4.html",
              "phase4-transfer.html":"phase4-transfer.html","phase3-1.html":"phase3-1.html",
              "sheet-enclosure.html":"sheet-enclosure.html","rim-network.html":"rim-network.html","detail-cleanup.html":"detail-cleanup.html",
              "seam-relax.html":"seam-relax.html","current-sheet.html":"current-sheet.html","phase5-results.html":"phase5.html"}
    stages = ("classify","simplify","simplify","coordinates","coordinates","simplify","simplify","simplify","simplify","simplify","simplify","fit")
    for (source,target),phase in zip(routes.items(),stages,strict=True):
        page = (docs / source).read_text(encoding="utf8")
        for local, public in routes.items():
            page = page.replace(f'href="{local}"', f'href="{public}"')
        entry = editor_entry(page,phase) if target != "current-sheet.html" else page
        (hosted / target).write_bytes(entry.encode("utf8"))
    shutil.copytree("benchmarks/phase3-1",hosted/"benchmarks/phase3-1",dirs_exist_ok=True)


def build(hosted=None):
    data = dataset(hosted)
    if len(data["records"]) != 109 or "pelvis-source-broad" not in data["media"]:
        raise ValueError("Missing Phase 1 records or rendered meshes")
    page = (HERE/"page.html").read_text(encoding="utf8")
    for name in ("style.css", "report.js", "loft.html", "loft.js"):
        page = page.replace("{{"+name+"}}", (HERE/name).read_text(encoding="utf8"))
    content = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    page = page.replace("{{dataset}}", content).replace("{{classification}}", "phase2.html" if hosted else "phase3-results.html")
    target = hosted/"index.html" if hosted else Path("docs/phase1-report.html")
    target.write_bytes((editor_entry(page,"extract") if hosted else page).encode("utf8"))
    if hosted:
        publish_reports(hosted)
    print(f"{target} / {len(data['media'])} figures / {target.stat().st_size:,} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, help="Build a fast-loading hosted version with separate images")
    build(parser.parse_args().site)
