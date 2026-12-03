"""Serve verified Phase 3.1 sheets and compute additional tolerance settings on demand."""
import io
import json
import sys
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile
import numpy as np
from lab_data import ROOT, medial, study
from archive import checked_ma
from render import load_ma

STORE = ROOT / "benchmarks/phase3-1"


def archived(name, digest):
    rows = json.loads((STORE / "current-sheet.json").read_text())["cases"]
    if rows[name]["source_sha256"] != digest:
        raise ValueError("The published sheet uses a different extraction.")
    with ZipFile(STORE / "current-sheet.zip") as archive:
        model = checked_ma(archive, name + "/sheet.ma", rows[name]["sha256"])
        return model, archive.read(name + "/sheet.ma"), archive.read(name + "/sheet.json")


def computed(raw, bone, tolerance, digest):
    path = str(ROOT / "experiments/sheet_simplification")
    if path not in sys.path:
        sys.path.append(path)
    from simplify_sheet import save_result, simplify
    model, record = simplify(raw, tolerance, float(np.linalg.norm(bone.extents)))
    record["source_sha256"] = digest
    with TemporaryDirectory() as folder:
        output = Path(folder) / "sheet.ma"
        save_result(output, model, record)
        return load_ma(output), output.read_bytes(), output.with_suffix(".json").read_bytes()


@lru_cache(maxsize=6)
def current(name, tolerance):
    if name not in ("scapula", "pelvis") or tolerance not in (.025, .05, .075):
        raise ValueError("Choose a sheet specimen and one of the editor tolerances.")
    info, bone, raw, _, _ = study(name)
    digest = info["medial_sha256"]
    return archived(name, digest) if tolerance == .05 else computed(raw, bone, tolerance, digest)


def sheet_view(name, tolerance):
    model, _, recipe = current(name, tolerance)
    record = json.loads(recipe)
    handles = {v for curve in record["curves"] for v in curve["controls"]}
    return dict(**medial(model), controls=len(handles), quality=record["attempts"][-1])


def export_sheet(name, tolerance):
    _, geometry, recipe = current(name, tolerance)
    stream = io.BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        archive.writestr("sheet.ma", geometry)
        archive.writestr("sheet.json", recipe)
    return stream.getvalue()
