"""Verify archived Phase 1 outputs and the inputs used by every measurement."""
import hashlib
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT = Path("benchmarks/phase1-comparison")


def digest(stream):
    result = hashlib.sha256()
    for block in iter(lambda: stream.read(1024*1024), b""):
        result.update(block)
    return result.hexdigest()


def archive_index():
    base = ROOT/"archives"
    hashes = json.loads((base/"sha256.json").read_text())
    if set(hashes) != {p.name for p in base.glob("*.zip")}:
        raise ValueError("Unexpected or missing archive")
    members = {}
    for name, expected in hashes.items():
        path = base/name
        with path.open("rb") as source:
            if digest(source) != expected:
                raise ValueError(path)
        add_members(path, members)
    return members


def add_members(path, members):
    with ZipFile(path) as archive:
        if archive.testzip():
            raise ValueError(path)
        for name in archive.namelist():
            item = PurePosixPath(name)
            if item.is_absolute() or ".." in item.parts or item.suffix.lower() == ".stl" or name in members:
                raise ValueError(name)
            members[name] = path


def check(name, expected, members):
    if name.startswith("runs/"):
        with ZipFile(members[name]) as archive, archive.open(name) as source:
            actual = digest(source)
    else:
        with Path(name).open("rb") as source:
            actual = digest(source)
    if actual != expected:
        raise ValueError(name)


def verify_power_clip():
    folder = Path("benchmarks/mattopo-power-clip")
    record = json.loads((folder/"results.json").read_text(encoding="utf-8"))
    runs = record["verified_runs"]
    members = {}
    for name, run in runs.items():
        path = folder/run["archive"]
        check(path.as_posix(), run["archive_sha256"], members)
        add_members(path, members)
        check(f"runs/phase1-clip-verified/mattopo/{name}/result.ma", run["aligned_thinned_sha256"], members)
    recovery = record["historical_archive_replay"]
    check("runs/phase1-clip-verified/archive-replay/scapula/result.ma", recovery["aligned_sha256"], members)
    print(f"Verified {len(runs)} repaired MATTopo runs and the archived scapula recovery")


def main():
    members = archive_index()
    records = [p for p in ROOT.glob("*/*.json") if p.parent.name != "archives"]
    for path in records:
        record = json.loads(path.read_text())
        check(record["surface"], record["input_sha256"], members)
        check(record["medial"], record["medial_sha256"], members)
        if [x["resolution"] for x in record["measurements"]] != [144, 216]:
            raise ValueError(path)
    print(f"Verified {len(records)} measurements, {len(members)} archived files")
    verify_power_clip()


if __name__ == "__main__":
    main()
