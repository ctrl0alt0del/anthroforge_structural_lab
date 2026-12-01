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


if __name__ == "__main__":
    main()
