"""Package the supplementary reconstruction benchmark and editable profiles."""
import base64
import json
from pathlib import Path
import shutil

ROOT = Path("benchmarks/cgal-loft")


def profiles_link(path, hosted):
    if hosted is None:
        return "data:application/zip;base64," + base64.b64encode(path.read_bytes()).decode("ascii")
    folder = hosted/"profiles"
    folder.mkdir(parents=True, exist_ok=True)
    name = path.parent.name + ".zip"
    shutil.copyfile(path, folder/name)
    return "profiles/"+name


def loft_data(hosted):
    cases = {}
    for path in sorted(ROOT.glob("*/results.json")):
        record = json.loads(path.read_text(encoding="utf8"))
        cases[record["specimen"]] = dict(variants=record["variants"],
                                        download=profiles_link(path.with_name("profiles.zip"), hosted))
    if len(cases) != 8:
        raise ValueError("Expected eight CGAL loft experiments")
    return dict(cases=cases, edit=json.loads((ROOT/"rib/edit.json").read_text()))
