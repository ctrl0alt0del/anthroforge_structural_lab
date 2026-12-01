"""Summarize recorded Phase 1 evidence against the pre-existing Phase 0 gates."""
import csv
import json
from pathlib import Path

ROOT = Path("benchmarks/phase1-comparison")
LIMITS = Path("benchmarks/phase0-v2/acceptance.json")


def values(path, limits):
    record = json.loads(path.read_text())
    last = record["measurements"][-1]
    first = record["measurements"][0]
    name = record["specimen"]
    gate = limits[name]["phase1_provisional_targets"]
    counts = record["topology"]["betti_z2"]
    return dict(group=path.parent.name, method=record["method"], specimen=name,
                vertices=record["topology"]["vertices"], betti=str(counts),
                topology_ok=counts == [1,int(name in ("ring","pelvis")),0],
                medium_limit=gate["medium_surface_p95_normalized"],
                **scores(last, first, gate))


def scores(last, first, gate):
    p95 = last.get("p95")
    valid = "iou" in last
    delta = abs(last["iou"]-first["iou"]) if valid and "iou" in first else None
    hole = last.get("projected_hole") or {}
    solid = last.get("solid_voxel_betti")
    reference = last.get("reference_voxel_betti")
    return dict(status=last.get("status","measured"), iou=last.get("iou"), p95=p95,
                medium_ok=p95 is not None and p95 <= gate["medium_surface_p95_normalized"],
                fine_ok=p95 is not None and p95 <= gate["fine_surface_p95_normalized"],
                solid_betti=solid, reference_betti=reference, solid_matches_reference=valid and solid == reference,
                chord_median=last.get("chord_relative_error_median"),
                chord_p95=last.get("chord_relative_error_p95"), delta_iou=delta,
                opening_coverage=hole.get("reference_opening_covered"))


def matrix_row(exp, title, method, case, limits):
    group = "baseline" if method == "voronoi" else "official"
    path = ROOT/group/f"{method}-{case}.json"
    if exp == "E02":
        stages = json.loads((Path("runs/phase1-official/cgal")/case/"analysis.json").read_text())["stages"]
        passing = [str(s["step"]) for s in stages if s["passes"]]
        return [exp,title,case,"measured",f"{len(stages)} stages; passing stages {','.join(passing) or 'none'}"]
    if (exp,case) == ("E04","scapula") and not path.exists():
        return [exp,title,case,"raw_measured_thinning_failed","Full-boundary alternative tetrahedralization completed; see sensitivity/ and failures.json"]
    row = values(path, limits)
    detail = f"Betti {row['betti']}; medium surface gate {row['medium_ok']}; {group}/{path.name}"
    return [exp, title, case, row["status"], detail]


def matrix(limits):
    methods = [("E01","CGAL curve skeleton","cgal"),("E02","CGAL meso-skeleton","cgal"),
               ("E03","Interior sampled Voronoi","voronoi"),("E04","MATTopo","mattopo"),
               ("E05","Q-MAT simplification","qmat"),("E06","MATFP","matfp")]
    with (ROOT.parent/"phase1-matrix.csv").open("w",newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["experiment","algorithm","specimen","status","notes"])
        for exp, title, method in methods:
            for case in sorted(limits):
                writer.writerow(matrix_row(exp, title, method, case, limits))


def main():
    limits = json.loads(LIMITS.read_text())["specimens"]
    rows = [values(p,limits) for p in sorted(ROOT.glob("*/*.json"))
            if p.parent.name in ("baseline","remesh","official","sampling")]
    with (ROOT/"summary.csv").open("w",newline="") as output:
        table = csv.DictWriter(output, fieldnames=list(rows[0]))
        table.writeheader()
        table.writerows(rows)
        for failure in json.loads((ROOT/"failures.json").read_text()):
            table.writerow({k: failure[k] for k in ("group","method","specimen","status")})
    matrix(limits)


if __name__ == "__main__":
    main()
