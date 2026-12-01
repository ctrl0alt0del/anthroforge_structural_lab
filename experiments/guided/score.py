"""Score frozen marked and unmarked outputs against hidden paired references."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from run import NAMES, OUT, np, source
import vtk
from guidance import mesh
from intersections import intersection_report
from phase0 import load, to_vtk, write_json
from phase1_extract import signed_distance
from phase1_fidelity import evaluate
from phase2_e07 import read_json
from phase2_gates import center_change, contrasts, fidelity_gate, layer_samples, memberships, pair_pass
from render import load_ma

BENCH = Path("benchmarks/guided-pilot")


def inward_points(surface, probes):
    distance = vtk.vtkImplicitPolyDataDistance()
    distance.SetInput(to_vtk(surface))
    nearest = [0.,0.,0.]
    mirrored = np.empty_like(probes)
    for i,p in enumerate(probes):
        distance.EvaluateFunctionAndGetClosestPoint(p,nearest)
        mirrored[i] = 2*np.asarray(nearest)-p
    return mirrored[signed_distance(surface)(mirrored)<0]


def paired_score(base, raised, probes, raw, diag, name):
    centers = [load_ma(p)[0] for p in (base,raised)]
    masks = [memberships(p,probes) for p in (base,raised)]
    row = contrasts(probes,raw,*masks,center_change(*centers,diag))
    row["variant_case"] = [name,"mattopo","ridge" if name=="plate_control" else "bump_small"]
    return dict(**row,feature_status=pair_pass(row))


def prior_guard(folder):
    model = load_ma(folder/"E13-50.ma")
    return intersection_report(mesh(model[0],model[1]))["pair_count"]


def arm_data(name, arm, root, folder, base, probes, raw, diag):
    path = root/name/arm
    record = read_json(path/"record.json")
    if "error" in record or record.get("skipped"):
        return record
    metric = record["measurement"]
    original = read_json(folder/"record.json")["original"]["measurements"]
    row = paired_score(base,path/"result.ma",probes,raw,diag,name)
    checks = [fidelity_gate(name,a,b,diag) for a,b in zip(original,metric["measurements"])]
    row.update(case_fidelity=checks,half_budget=bool(metric["topology"]["vertices"]<=np.ceil(record["original_vertices"]*.5)))
    return dict(**row,record=record,clean_fine=evaluate(source(name,"base")[1],path/"result.ma",216))


def extra_checks(name, root, arm, data, comparison, inward):
    common = memberships(root/name/"base/result.ma",inward) & memberships(root/name/"auto/result.ma",inward)
    mask = memberships(root/name/arm/"result.ma",inward)
    n = int(common.sum())
    loss = float((common & ~mask).sum()/n) if n else None
    delta = data["clean_fine"]["iou"]-comparison["clean_fine"]["iou"]
    return dict(interior_supported=n,interior_lost=int((common & ~mask).sum()),interior_loss=loss,clean_iou_delta=delta,
                collateral_pass=loss is not None and loss<=.05 and delta>=-.01)


def score_case(job):
    name,root,arm = job
    base,raised = [source(name,a) for a in ("base","auto")]
    smooth,surface = [load(x[1]) for x in (base,raised)]
    probes = layer_samples(smooth,surface)
    raw = ~memberships(base[0]/"original.ma",probes) & memberships(raised[0]/"original.ma",probes)
    diagonal = np.linalg.norm(smooth.extents)
    old = paired_score(base[0]/"E13-50.ma",raised[0]/"E13-50.ma",probes,raw,diagonal,name)
    old["crossings"] = prior_guard(raised[0])
    return case_arms(name,root,arm,raised[0],smooth,probes,raw,diagonal,old)


def case_arms(name, root, arm, folder, smooth, probes, raw, diag, old):
    base = root/name/"base"
    baseline = read_json(base/"record.json")
    report = dict(name=name,historical=old,base=baseline)
    if "error" in baseline:
        return report
    for method in ("auto",arm):
        if (root/name/method/"record.json").exists():
            report[method] = arm_data(name,method,root,folder,base/"result.ma",probes,raw,diag)
    if all("record" in report.get(m,{}) for m in ("auto",arm)):
        report[arm].update(extra_checks(name,root,arm,report[arm],report["auto"],inward_points(smooth,probes)))
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root",type=Path,default=OUT)
    cli.add_argument("--arm",choices=("simulated","operator"),default="simulated")
    cli.add_argument("--output",type=Path,default=None)
    cli.add_argument("--jobs",type=int,default=3)
    args = cli.parse_args()
    with ProcessPoolExecutor(args.jobs) as pool:
        rows = list(pool.map(score_case,[(n,args.root,args.arm) for n in NAMES]))
    args.output = args.output or (BENCH/"results.json" if args.arm=="simulated" else args.root/"operator-scores.json")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    write_json(args.output,rows)


if __name__=="__main__":
    main()
