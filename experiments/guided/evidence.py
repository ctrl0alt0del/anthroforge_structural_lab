"""Package pilot meshes and verify outputs, their replay and the protected ridge."""
import argparse
import hashlib
from zipfile import ZIP_DEFLATED, ZipFile

from run import NAMES, OUT, Path, hash_file, load, np, read_json, source, write_json
from score import BENCH
from guidance import stroke_owners
from render import load_ma
from scipy.spatial import cKDTree

ARCHIVE = BENCH/"meshes.zip"
MANIFEST = BENCH/"verification.json"


def ridge_stars(model, owners, remap):
    return {tuple(sorted(remap[f])) for f in model[1] if owners.intersection(f)}


def verify_ridge():
    name = "plate_control"
    folder,path = source(name,"auto")
    old,new = [load_ma(f) for f in (folder/"original.ma",OUT/name/"simulated/result.ma")]
    stroke = read_json(OUT/name/"simulated/record.json")["mark"]["vertices"]
    owners = stroke_owners(load(path),old,stroke)
    distance,ids = cKDTree(old[0]).query(new[0])
    if max(distance)>1e-9 or len(set(ids))!=len(ids) or not owners.issubset(ids):
        raise ValueError("Protected centres or source correspondence changed")
    before = ridge_stars(old,owners,np.arange(len(old[0])))
    after = ridge_stars(new,{i for i,v in enumerate(ids) if v in owners},ids)
    if before!=after:
        raise ValueError("Protected ridge star changed")
    return dict(owners=len(owners),incident_faces=len(before))


def case_hashes():
    for name in NAMES:
        for arm in ("base","auto","simulated"):
            file = OUT/name/arm/"result.ma"
            record = read_json(file.with_name("record.json"))
            if hash_file(file)[0]!=record["measurement"]["sha256"] or record["attempts"][-1]["crossings"]!=0:
                raise ValueError(file)
            yield file,record["measurement"]["sha256"]


def package(repeat):
    files = dict(case_hashes())
    with ZipFile(ARCHIVE,"w",ZIP_DEFLATED) as archive:
        for file,digest in files.items():
            member = file.relative_to(OUT)
            if hash_file(repeat/member)[0]!=digest:
                raise ValueError(f"Replay mismatch: {member}")
            archive.write(file,member.as_posix())
    write_json(MANIFEST,dict(archive_sha256=hash_file(ARCHIVE)[0],exact_replays=len(files),ridge=verify_ridge(),
                             files={p.relative_to(OUT).as_posix():d for p,d in files.items()}))


def verify():
    record = read_json(MANIFEST)
    if hash_file(ARCHIVE)[0]!=record["archive_sha256"]:
        raise ValueError("Archive fingerprint mismatch")
    with ZipFile(ARCHIVE) as archive:
        if set(archive.namelist())!=set(record["files"]) or len(record["files"])!=3*len(NAMES):
            raise ValueError("Unexpected archive membership")
        for member,digest in record["files"].items():
            if hashlib.sha256(archive.read(member)).hexdigest()!=digest:
                raise ValueError(member)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repeat",type=Path)
    args = cli.parse_args()
    if args.repeat:
        package(args.repeat)
    verify()
    print("Verified archived pilot geometry.")
