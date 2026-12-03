"""Carry an explicitly applied same-specimen tool recipe into the coordinate workspace."""
from functools import lru_cache
from lab_feature import changed, check_edit_source, criteria
from lab_data import outward
from part_edit import source_hash
from model import recipe, result, specimen
from pruning import lattice_mask, reference, removal, selection, signature
from medial_volume import surface_from_mask


def bindings(name):
    check_edit_source(name)
    return dict(radius="anthroforge.medial.v1."+name+"."+specimen(name).original["sha256"],
                branch="anthroforge.pruning.v1."+name+"."+signature(name),
                pick="anthroforge.surface-part.v1."+name+"."+source_hash(name))


def tool_recipe(name, item):
    kind = item["kind"]
    if bindings(name).get(kind)!=item["signature"] or kind not in ("pick","radius","branch"):
        raise ValueError("The tool edit belongs to another source or specimen.")
    raw = item["recipe"]
    if kind=="pick":
        raw = dict(vertex=raw,settings={"mode":"part","scale":25,"reach":0}) if type(raw)==int else raw
        return kind,name,criteria(name,dict(vertex=raw["vertex"],**raw["settings"]))
    if kind=="radius":
        return kind,name,recipe(name,raw)
    return kind,name,selection(name,raw)


@lru_cache(maxsize=4)
def tool_surface(kind,name,options):
    if kind=="pick":
        return changed(*options)[0]
    model = result(name,options)[0] if kind=="radius" else removal(name,options)[0]
    lattice,_ = reference(name)
    return outward(surface_from_mask(lattice_mask(model,lattice),*lattice[:2]))
