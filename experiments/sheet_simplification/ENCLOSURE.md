# Phase 3.1 · Enclosing boundaries

An enclosing rim can prevent the empty spaces seen in the broad view of E11. We tested this on the original scapula and hip MATTopo complexes, using each specimen's archived broad camera. Each method used the same settings for both bones. The interactive viewer includes two independent edge-on views. [Interactive results](../../docs/sheet-enclosure.html) · [Measurements and source hashes](../../benchmarks/phase3-1/enclosure.json) · [Candidate meshes and source-face witnesses](../../benchmarks/phase3-1/enclosure.zip)

| Setting and candidate | Scapula faces | Hip faces | Worst sampled 3D distance, scapula / hip | Broad-view area added, scapula / hip |
|---|---:|---:|---:|---:|
| Original MATTopo | 4,831 | 4,871 | 0% / 0% | 0% / 0% |
| 1%, bounded 3D collapse | 2,729 | 3,018 | 0.84% / 0.85% | 0.69% / 0.64% |
| 2%, quadric 3D collapse | 1,561 | 2,390 | 1.59% / 1.75% | 1.72% / 2.57% |
| 2%, single enclosing sheet | 121 | 184 | 14.67% / 9.77% | 2.84% / 2.10% |

These six candidate meshes covered the full projected input to numerical precision and had zero detected crossings. At 2% the quadric collapse kept the original count of connected components, loops and cavities. Its radius errors were 1.25% and 1.77% of bone diagonal. Its junction edges fell from 1,438 to 564 and from 1,722 to 941. The broad-view openings lost 18.05% and 8.05% of their own area. The two edge-on views respectively missed 2.71% and 1.28% of the scapula, and 2.51% and 1.94% of the hip. Anatomical identity of every surviving branch is unverified. The single enclosing sheet lost 31.01% and 31.82% of the scapula edge-on, and 41.71% and 23.73% of the hip.

The 1% setting of the quadric method exceeded 1% in both specimens. The original-face cover scored within the 1% sampled distance and radius bounds on both, but introduced 114 independent loops in the scapula and raised the hip count from one to 183. Comparing all candidates at the same setting keeps these failures visible.

## Geometry and checks

- **Bounded 3D collapse** uses the earlier accumulated endpoint travel and scalar-radius criterion. **Quadric 3D collapse** ranks by summed incident-plane quadric, limits accumulated scalar changes and imposes an individual edge travel cap of six times the setting. Both keep existing mesh link and orientation checks, disallow a collapse that would leave a free edge, and replay with colliding vertices locked when needed. A proposed collapse must cover the projected triangles it removes. Coverage comes from the new local star and any still-present, overlapping original triangles. Each accepted move has a numerical area allowance of at most one trillionth of the starting area divided by source vertex count. The resulting projection and 3D errors are checked independently against the serialized mesh.
- **Single enclosing sheet** constructs a polygonal union of the projected source triangles. It simplifies the rim, offsets chords to support their original boundary chain, caps acute mitres, and unions the fitted exterior with the original exterior. Interior rings use the inverse containment check. Ring fitting is refined until added area is within twice the selected fractional setting. The fit preserves at least 95% of every opening larger than one millionth of the original footprint area. Triangle nodes get the median depth and radius of projected source hits. Outside the original footprint we sample the nearest projected source triangle. One depth value cannot encode overlaid sheets. The contour tolerance and interior triangle spacing govern face count independently.
- **Original-face cover** permits a source triangle to be represented by a retained triangle when all three source corners have witnesses within the position and radius budgets on that same triangle. Barycentric interpolation extends that correspondence across the source face. A deletion must also preserve the broad-view union. A tree on source vertex–face incidence adds original triangles to restore connectivity. The selected triangles and per-source-face witness IDs are archived so that coverage can be checked separately from the nearest-point radius metric. This method may open holes.
- **Earlier strict result** reuses the archived combined candidate. The original matched rim/junction rules and the new one-sided projection test are different objectives. A lower bound on preserving all junctions comes from tracing constant-valence junction arcs. Each surviving arc needs at least one edge and the same number of incident triangle sides. Dividing their total by three and rounding up gives at least 1,319 scapula or 1,631 hip triangles even if the outer rim moves freely. The bound does not claim an attainable minimum.

All records include two-way sampled 3D distance, nearest-point radius error, broad and edge-on projected area gained and lost, coverage of the largest opening, crossing counts, homology, free edges and junction correspondence. The shape and radius samples are spaced at most 0.25% of bone diagonal. Film-plane polygon areas are computed in double precision. Neither matching homology nor the sampled 3D test proves every local feature was preserved. All 24 newly generated geometries and metrics were independently reproduced on the same toolchain. Six archived baseline rows complete the comparison.

## Reproduction

Use the lab Python 3.10 environment, prepared local bone inventory and existing Release analysis executables. The auxiliary packages can be installed into a disposable directory. The Python Triangle wrapper invokes Shewchuk's constrained triangulation code, whose published terms restrict commercial distribution. Shapely uses GEOS polygon operations and libigl supplies the point-to-triangle queries. These packages are used only for this experiment. [Triangle usage and terms](https://www.cs.cmu.edu/~quake/triangle.html) · [GEOS outer-hull research and API](https://libgeos.org/doxygen/classgeos_1_1simplify_1_1PolygonHullSimplifier.html) · [Shapely union](https://shapely.readthedocs.io/en/stable/reference/shapely.union_all.html)

```powershell
$w = 'runs/enclosure-reproduction'
$src = 'experiments/sheet_simplification'
$py = '.\.venv\Scripts\python.exe'
uv pip install --python $py --no-deps --target "$w/deps" shapely==2.1.2 libigl==2.6.3 triangle==20250106
$env:PYTHONPATH = (Resolve-Path "$w/deps").Path
foreach ($run in @($w,"$w/replay")) {
    foreach ($bone in @('scapula','pelvis')) {
        & $py "$src/enclosing_run.py" $run $bone
    }
}
& $py "$src/enclosing_publish.py" $w
```
