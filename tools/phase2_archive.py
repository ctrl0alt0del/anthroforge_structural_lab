"""Package portable Phase 2 evidence and verify archives and output geometry hashes."""
import argparse
import hashlib
import platform
from importlib.metadata import version
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from inventory import hash_file
from phase0 import write_json
from phase2_e07 import read_json
from phase2_gates import require_complete

FINAL = Path("runs/phase2-final")
INPUTS = Path("runs/phase2-inputs-full")
MATCHED = Path("runs/phase2-matched-inputs")
REPEAT = Path("runs/phase2-final-repeat/verification.json")
OUTPUT = Path("benchmarks/phase2")


def extraction(root, row):
    name,variant,method = (row[k] for k in ("name","variant","method"))
    folder = root/variant/method/name
    patterns = ["result.ma","resources.txt","*.log","centres.xyz","edges.txt","source.map","areas.csv",
                "stage-*.off","stage-*.map","quality_sf.obj","alignment.json","work/*","out/mat/*.ma","out/mat/*.ma_dup"]
    for pattern in patterns:
        yield from folder.glob(pattern)
    if method=="mattopo":
        yield from (root/variant/"tet"/name).glob("quality.*")
        yield from (root/variant/"mattopo-raw"/name).glob("*")


def evidence(name):
    for folder in FINAL.glob(name+"-*"):
        yield from (p for p in folder.iterdir() if p.suffix in (".ma",".json",".npy",".npz"))
    qmat = FINAL/("qmat-"+name)
    for fn in ("metrics.json","result.ma","exit-code.txt","resources.txt","stdout.log","stderr.log"):
        if qmat.is_dir():
            yield qmat/fn
    for root in (INPUTS,MATCHED):
        for row in read_json(root/"index.json"):
            if row["name"]==name:
                yield from extraction(root,row)


def bundle(path, paths):
    with ZipFile(path,"w",ZIP_DEFLATED,compresslevel=6) as archive:
        for file in sorted(set(paths)):
            archive.write(file,file.as_posix())
    return dict(sha256=hash_file(path)[0],bytes=path.stat().st_size)


def code_hashes():
    sources = [*Path("tools").glob("phase2*.py"),*Path("experiments/phase2").glob("*")]
    return {s.as_posix():hashlib.sha256(s.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
            for s in sorted(sources) if s.suffix in (".py",".sh",".json")}


def package():
    require_complete(FINAL)
    dest = OUTPUT/"archives"
    dest.mkdir(parents=True,exist_ok=True)
    names = sorted({read_json(p)["case"][0] for p in FINAL.glob("*/record.json")})
    archives = {n+".zip":bundle(dest/(n+".zip"),evidence(n)) for n in names}
    shared = [INPUTS/"index.json",MATCHED/"index.json",*INPUTS.glob("surfaces/*.obj"),REPEAT]
    archives["inputs.zip"] = bundle(dest/"inputs.zip",shared)
    packages = ("numpy","scipy","numba","vtk","trimesh","scikit-image","meshpy","matplotlib","meshio","rtree")
    versions = {p:version(p) for p in packages}
    write_json(OUTPUT/"manifest.json",dict(cases=57,archives=archives,python=platform.python_version(),
               platform=platform.platform(),packages=versions,phase1_e07_git="19a930a5566f323f7f01a3849813547cc0b3885c",
               upstream_pins="experiments/phase1/upstream.json",source_sha256_lf=code_hashes()))


def verify_case(archive, path):
    import json
    record = json.loads(archive.read(path))
    levels = [r for rows in record["experiments"].values() for r in rows]
    e07 = json.loads(archive.read(path.replace("record.json","E07.json")))
    for row in [record["original"],*levels,*e07]:
        member = path.removesuffix("record.json")+row["file"]
        if hashlib.sha256(archive.read(member)).hexdigest()!=row["sha256"]:
            raise ValueError(member)
    return tuple(record["case"])


def verify():
    manifest = read_json(OUTPUT/"manifest.json")
    cases,members = set(),set()
    for name,item in manifest["archives"].items():
        path = OUTPUT/"archives"/name
        if hash_file(path)[0]!=item["sha256"]:
            raise ValueError(path)
        with ZipFile(path) as archive:
            names = archive.namelist()
            if archive.testzip() or members.intersection(names) or any(p.lower().endswith(".stl") for p in names):
                raise ValueError(name)
            members.update(names)
            cases.update(verify_case(archive,p) for p in names if p.endswith("/record.json"))
    if len(cases)!=manifest["cases"] or manifest["source_sha256_lf"]!=code_hashes():
        raise ValueError("Incomplete cases or mismatched experiment source hashes")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--verify",action="store_true")
    if not cli.parse_args().verify:
        package()
    verify()
    print("Verified Phase 2 archives, per-level geometry hashes and source fingerprints.")
