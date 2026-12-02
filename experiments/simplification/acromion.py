"""Assess native candidate boundaries against the previously saved acromion pick."""
import argparse
import csv
import io
import json
import sys
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from boundary_inputs import CURRENT, ROOT, manifest
from phase0 import load


def editor_reference(surface, info):
    sys.path.insert(0,str(ROOT/"experiments/editor"))
    from selection_control import resolve, settings
    from part_edit import source_hash
    example = json.loads((ROOT/"experiments/editor/scapula-example.json").read_text())
    if source_hash("scapula") != info["surface_sha256"] or example["sourceHash"] != info["surface_sha256"]:
        raise ValueError("Acromion seed source mismatch")
    target = resolve("scapula",example["vertex"],settings(example["settings"])).faces
    if len(target) != len(surface.faces):
        raise ValueError("Acromion mask face order mismatch")
    return example["vertex"],target


def patch_graph(surface, labels):
    a,b = labels[surface.face_adjacency].T
    edges = surface.face_adjacency_edges
    lengths = np.linalg.norm(np.diff(surface.vertices[edges],axis=1)[:,0],axis=1)
    graph = np.zeros((labels.max()+1,)*2)
    np.add.at(graph,(a,b),lengths)
    graph += graph.T.copy()
    np.fill_diagonal(graph,0)
    return graph


def connected(mask, graph):
    indices = np.flatnonzero(mask)
    if not len(indices):
        return False
    reached = np.zeros_like(mask)
    reached[indices[0]] = True
    while True:
        more = mask & (reached | graph[reached].any(axis=0))
        if np.array_equal(more,reached):
            return reached.sum() == len(indices)
        reached = more


def seeded_unions(start, areas, graph):
    bits = np.arange(len(areas))
    for code in range(1,2**len(areas)):
        mask = (code >> bits & 1).astype(bool)
        if not mask[start] or not connected(mask,graph):
            continue
        yield mask


def match(area, reference, candidate):
    common = area[reference & candidate].sum()
    return dict(precision=float(common/area[candidate].sum()), recall=float(common/area[reference].sum()),
                iou=float(common/area[reference | candidate].sum()), area=float(area[candidate].sum()/area.sum()))


def candidate_masks(surface, patches, regions, seed, reference):
    area = surface.area_faces
    faces = surface.vertex_faces[seed]
    faces = faces[faces>=0]
    start = np.bincount(patches[faces],weights=area[faces]).argmax()
    graph = patch_graph(surface,patches)
    areas = np.bincount(patches,weights=area)
    candidates = list(seeded_unions(start,areas,graph))
    neck = [m for m in candidates if areas[m].sum() <= surface.area/2 and connected(~m,graph)]
    compact = min(neck,key=lambda m:graph[np.ix_(m,~m)].sum()**2/areas[m].sum())
    target = np.bincount(patches,weights=area*reference,minlength=len(areas))
    best = max(candidates,key=lambda m:target[m].sum()/(areas[m].sum()+target[~m].sum()))
    region = np.unique(regions[patches==start]).item()
    return dict(region=regions==region, seed_patch=patches==start, neck_union=compact[patches], oracle=best[patches])


def assess(out):
    info = next(i for i in manifest(CURRENT) if i["specimen"]=="scapula")
    surface = load(ROOT/info["surface"])
    seed, reference = editor_reference(surface,info)
    with ZipFile(CURRENT/"face-labels.zip") as archive, np.load(io.BytesIO(archive.read("scapula.npz"))) as f:
        patches = f["segments"]
        masks = candidate_masks(surface,patches,f["region"],seed,reference)
    np.savez_compressed(out/"acromion.npz",reference=reference,**masks)
    rows = [dict(candidate=k,patches=" ".join(map(str,np.unique(patches[m]))),**match(surface.area_faces,reference,m))
            for k,m in masks.items()]
    with (out/"acromion.csv").open("w",newline="") as file:
        writer = csv.DictWriter(file,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out",type=Path)
    assess(cli.parse_args().out)
