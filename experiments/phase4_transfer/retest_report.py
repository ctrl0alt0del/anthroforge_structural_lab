"""Embed the verified measurements and views into the Phase 4 atlas."""
import base64
import csv
from html import escape
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "benchmarks/phase4-sheet-5pct"
NAMES = {"pelvis": "Right hip bone", "scapula": "Scapula", "rib": "Rib", "femur": "Femur"}
SURFACES = {"source": "Original bone surface", "restored-0%": "0% · full sheet", "restored-5%": "5% · simplified sheet"}


def rows(name):
    with (DATA / (name + ".csv")).open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def cells(values):
    return "<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in values) + "</tr>"


def integer(value):
    return f"{int(value):,}" if value else "—"


def wall_table():
    return "".join(cells([NAMES[r["specimen"]], SURFACES[r["surface"]], integer(r["medial_faces"]),
                          integer(r["surface_faces"]), f'{float(r["facing_coverage"]):.2%}',
                          integer(r["middle_crossings"])]) for r in rows("walls"))


def chart_table():
    records, result = rows("uv"), []
    for name in ("pelvis", "scapula"):
        for method in ("uniform", "harmonic", "spectral"):
            trials = [r for r in records if (r["specimen"], r["method"]) == (name, method)]
            good = [r for r in trials if r["valid_uv"] == "True"]
            share = sum(float(r["area"]) for r in good) / sum(float(r["area"]) for r in trials)
            result.append(cells([NAMES[name], method.capitalize(), f"{len(good)} / {len(trials)}", f"{share:.1%}"]))
    return "".join(result)


def plot(name):
    data = base64.b64encode((DATA / (name + ".png")).read_bytes()).decode()
    alt = f'{NAMES[name]} wall support at 0% and 5%, its simplified medial sheet and the largest chart flattened'
    return f'<figure><h3>{NAMES[name]}</h3><img width="1045" height="717" src="data:image/png;base64,{data}" alt="{alt}"></figure>'


def section():
    text = (HERE / "retest_section.html").read_text(encoding="utf8")
    return Template(text).substitute(walls=wall_table(), charts=chart_table(), pelvis=plot("pelvis"), scapula=plot("scapula"))
