"""Resolve one guided medial sheet for the editor viewport, reconstruction and export."""
import hashlib
import io
import json
import sys
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile
import numpy as np
from lab_data import ROOT, common_frame, medial, outward, study, triangles
from medial_volume import surface_from_medial
from lab_feature import changed
from model import specimen
from guidance import shrink_radii
from pruning import all_edges
from phase1_extract import write_ma
from render import load_ma

sys.path.append(str(ROOT / "experiments/sheet_simplification"))
from simplify_sheet import save_result, simplify


def check_resolution(value):
    if type(value) not in (int, float) or not np.isfinite(value) or not 0 <= value <= .075:
        raise ValueError("Choose a sheet tolerance from 0% to 7.5%.")
    if abs(value * 200 - round(value * 200)) > 1e-9:
        raise ValueError("Use a half-percent step for sheet resolution.")
    return float(value)


def edited_input(name, feature, info, labels):
    if hashlib.sha256(specimen(name).ma).hexdigest() != info["medial_sha256"]:
        raise ValueError("The feature edit uses a different medial extraction.")
    surface, native, stats = changed(*feature)
    if native is None:
        _, source, raw, _, _ = study(name)
        return relief_input(source, raw, surface, labels)
    kept = np.delete(np.arange(len(labels)), stats["removed_indices"])
    with TemporaryDirectory() as folder:
        path = Path(folder) / "edited.ma"
        path.write_bytes(native)
        return load_ma(path), native, labels[kept], kept, "feature cut"


def relief_input(source, raw, target, labels):
    model = shrink_radii(outward(source), target, raw)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "relief.ma"
        write_ma(path, model[0], model[-1], all_edges(model), model[1])
        return load_ma(path), path.read_bytes(), labels, np.arange(len(labels)), "relief radius transfer"


@lru_cache(maxsize=6)
def sheet_input(name, feature):
    info, _, raw, fields, _ = study(name)
    if info["extractor"] != "mattopo":
        raise ValueError("Sheet resolution requires a routed MATTopo extraction.")
    labels = np.column_stack((fields["centre_regions"], fields["centre_patches"]))
    if feature:
        return edited_input(name, feature, info, labels)
    with ZipFile(ROOT / info["medial_archive"]) as archive:
        native = archive.read(info["medial_member"])
    return raw, native, labels, np.arange(len(labels)), "extraction"


def fitted(raw, tolerance, diagonal, labels):
    output, record = simplify(raw, tolerance, diagonal, labels)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "sheet.ma"
        save_result(path, output, record)
        return load_ma(path), path.read_bytes(), record


def full_resolution(raw, native, diagonal):
    quality = dict(position=0., radius=0., faces=len(raw[1]))
    record = dict(tolerance=0., diagonal=diagonal, attempts=[quality], curves=[],
                  source_vertices=list(range(len(raw[0]))), source_faces=list(range(len(raw[1]))))
    return raw, native, record


def centre_tags(fields, labels, vertices):
    regions, first = np.unique(fields["region"], return_index=True)
    output = labels[vertices]
    dimensions = fields["dimension"][first[np.searchsorted(regions, output[:, 0])]]
    return dict(centre_dimensions=dimensions.tolist(), centre_regions=output[:, 0].tolist(),
                centre_patches=output[:, 1].tolist())


@lru_cache(maxsize=8)
def current(name, tolerance, feature=None):
    check_resolution(tolerance)
    raw, native, labels, kept, origin = sheet_input(name, feature)
    info, bone, _, fields, _ = study(name)
    diagonal = float(np.linalg.norm(bone.extents))
    model, data, record = (fitted(raw, tolerance, diagonal, labels) if tolerance else full_resolution(raw, native, diagonal))
    record.update(source_sha256=hashlib.sha256(native).hexdigest(), routed_sha256=info["medial_sha256"],
                  guidance="dimensions-and-patch-boundaries", input_kind=origin, input_routed_vertices=kept.tolist(),
                  **centre_tags(fields, labels, record["source_vertices"]))
    return model, data, record


@lru_cache(maxsize=4)
def restored(name, tolerance, feature=None):
    model = current(name, tolerance, feature)[0]
    _, bone, original, _, _ = study(name)
    grid = common_frame(bone, {"original": original, "selected": model})
    return outward(surface_from_medial(model, grid))


def sheet_view(name, tolerance, feature=None, solid=False):
    model, _, record = current(name, tolerance, feature)
    handles = {v for curve in record["curves"] for v in curve["controls"]}
    detail = dict(controls=len(handles) if tolerance else None, quality=record["attempts"][-1],
                  input_kind=record["input_kind"], triangles=len(model[1]))
    if solid:
        surface = restored(name, tolerance, feature)
        return dict(**detail, geometry=triangles(surface.vertices, surface.faces), surface_faces=len(surface.faces))
    return dict(medial(model), **detail)


def export_sheet(name, tolerance, feature=None):
    _, geometry, record = current(name, tolerance, feature)
    stream = io.BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        archive.writestr("sheet.ma", geometry)
        archive.writestr("sheet.json", json.dumps(record, allow_nan=False))
    return stream.getvalue()
