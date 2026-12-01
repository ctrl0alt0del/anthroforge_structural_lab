"""Package reproducible Phase 1 evidence by specimen with project-relative member names."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

ARCHIVES = Path("benchmarks/phase1-comparison/archives")
SPECIMENS = Path("benchmarks/phase0-v2/meshes")
OFFICIAL = Path("runs/phase1-official")
FINAL = Path("runs/phase1-final")


def topo_evidence(specimen):
    paths = {OFFICIAL/"mattopo"/specimen/"quality.json"}
    if (Path("runs/phase1-sensitivity/mattopo")/specimen).is_dir():
        paths.add(OFFICIAL/"mattopo"/specimen/"input.json")
    for base in (Path("runs/phase1-batch"), Path("runs/phase1-sensitivity")):
        for key in ("mattopo", "mattopo-raw"):
            run = base/key/specimen
            for pattern in ("alignment.json","result.ma","work/*","out/mat/*.ma*","quality_sf.obj"):
                paths.update(p for p in run.glob(pattern) if p.is_file())
    return paths


def files(specimen, group):
    if group == "sampling":
        return sorted(Path("runs/phase1-sampling").glob(f"*/{specimen}/*"))
    parent = FINAL if group == "mattopo" else OFFICIAL
    base = parent/group/specimen
    patterns = ["*.map", "*.off", "result.ma", "*.csv", "*.xyz", "edges.txt",
                "analysis.json", "resources.txt", "stdout.log", "stderr.log"]
    if group in ("matfp", "mattopo"):
        patterns = ["alignment.json", "result.ma", "work/*", "out/mat/*.ma*", "out/input_scaled/*", "quality_sf.obj"]
    paths = {p for pattern in patterns for p in base.glob(pattern) if p.is_file()}
    if group in ("matfp", "mattopo"):
        paths.update((parent/(group+"-raw")/specimen).glob("*"))
    if group == "mattopo":
        paths.update(topo_evidence(specimen))
    return sorted(paths)


def save(path, members):
    if not members or any(p.suffix.lower() == ".stl" for p in members):
        raise ValueError(f"Invalid member list for {path}")
    with ZipFile(path, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
        for source in members:
            info = ZipInfo(source.as_posix(), (2026, 1, 1, 0, 0, 0))
            archive.writestr(info, source.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=6)
    with ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError(path)


def pack(group):
    ARCHIVES.mkdir(exist_ok=True)
    for case in sorted(p.name for p in SPECIMENS.iterdir() if p.is_dir()):
        members = files(case, group)
        if group == "mattopo" and not (FINAL/group/case/"work/exit-code.txt").exists():
            continue
        save(ARCHIVES/f"{group}-{case}.zip", members)


def index():
    items = {}
    for path in sorted(ARCHIVES.glob("*.zip")):
        items[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    (ARCHIVES/"sha256.json").write_text(json.dumps(items, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("groups", nargs="+", choices=["cgal","qmat","matfp","mattopo","sampling"])
    for group in cli.parse_args().groups:
        pack(group)
    index()
