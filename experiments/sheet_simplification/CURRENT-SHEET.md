# Current MATTopo sheet simplifier

The sheet path takes the original medial vertices, radii, edges and triangles as input. One public setting controls how much the result may depart from that extraction. For the benchmark the setting is 5% of the bone bounding-box diagonal. The hip and scapula use identical code and settings. The ring and bent plate serve as additional controls. [Compare the results](../../docs/current-sheet.html)

## Algorithm

1. **Remove a supported patch.** Cut the input into patches along edges incident to a number of faces other than two. Consider a patch for removal only if the remaining local sheet supports its sampled positions and interpolated radii. Rank candidates by the larger of these two errors and reevaluate support as neighbors disappear. Each accepted patch has a sequence of elementary collapses fixing its entire attachment. Recompute patches after a sweep. Explicit free edges and their sheet attachments stay fixed.
2. **Choose a coarse triangulation.** Rank directed edge contractions by plane-quadric error and radius change. Open rims and shared edges contribute line quadrics. Simplicial link, local incidence, orientation and crossing checks screen contractions. Preserve the input winding and the identities of surviving source faces.
3. **Fit the shared curves and sheet together.** Trace the actual rim and junction graph. A stroke can cross a change in edge incidence. At a multi-way junction a continuation needs shared patch ownership and a mutually preferred tangent. Spatial point contacts terminate the trace. Fit the coarse sheet to source triangle samples using barycentric correspondences. The least-squares solve emphasizes samples with larger residuals, smooths displacement differences between neighbors and draws strokes toward the chord between their two shoulders. Shared vertices have a single location. Fit piecewise-linear controls in position and radius, splitting spans when a chord would fold or intersect incident triangles.
4. **Remove redundant triangles and verify.** Lock the curve handles and contract any remaining eligible edges. Reindex each retained segment and its interpolation weights. Independently sample the original and output triangle interiors in both directions, at a spacing of 0.25% of the diagonal. Accept only if the maximum sampled position and radius errors fit the requested budget, the output has zero triangle crossings and the tested source opening centers stay clear. An unsuccessful proposal is retried from the original at a smaller working scale. Exhausting the search reports the failed checks.

The package pairs each native `.ma` with JSON containing source vertex and face identities, the retraction certificates, the original-index edge contractions, controls, per-edge incidence and interpolation weights. Each interior mesh vertex outside the curve network remains independently editable. The curve-handle count covers the network only. Replaying the bindings reproduces every exported position and radius. [Download the four models](../../benchmarks/phase3-1/current-sheet.zip)

## Evidence and limits

| Input | Original triangles | Previous automatic triangles | Current triangles | Curve handles | Maximum sampled position error | Maximum sampled radius error |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Hip | 4,871 | 473 | 146 | 92 | 4.44% | 2.74% |
| Scapula | 4,831 | 468 | 189 | 115 | 3.88% | 2.41% |
| Bent plate | 4,441 | — | 29 | 13 | 4.61% | 1.93% |
| Ring | 3,645 | — | 84 | 109 | 4.49% | 3.51% |

The independent homology calculation retained one component in every case and one loop each on the hip and ring. Triangle crossing counts were zero. The opening check tests one sightline per sufficiently large projected hole along each of three principal views. Projected outline area can change substantially under the 3D distance allowance. In the side view the result loses about 43% of the original hip sheet footprint and 35% of the scapula footprint. These comparisons measure the extracted medial sheet. Greedy search and finite sampling provide empirical reductions and errors. [Full measurements and rejected proposals](../../benchmarks/phase3-1/current-sheet.json)

The marked hip paths are held out of the simplifier. For evaluation the scorer finds a continuous output subpath by matching its shoulders and samples to the archived path in 3D. The nearest qualifying match can run through a different branch. At 5% the bottom notch becomes straight over the matched interval. The right step sits closer to the old guide but its path has more excess length. The top flap lies farther from its guide. The left spike has no qualifying counterpart. The atlas can zoom to each location. Earlier staged and mark-guided experiments remain available for comparison. [Marked experiment](../../docs/seam-relax.html)

## Run

The editor runs the same fitting pipeline with the final Phase 2 dimensional regions and CGAL patch labels. During both triangulation passes, a contraction crossing either label is charged at least its full travel distance. The original benchmark above used geometric costs alone. The editor starts at full detail and offers a resolution slider through 7.5% of the bone diagonal. At 5%, the guided hip has 143 faces and the scapula has 194. Restored mesh previews the union of balls interpolated over the selected geometry. Export downloads the selected medial geometry and its source mapping. [Editor workflow](../editor/README.md)

For other tolerances use the lab Python environment with NumPy, SciPy, trimesh, matplotlib, Shapely 2.1.2 and libigl 2.6.3. Build the repository's `aflab_intersections` executable for the native crossing check. The benchmark additionally needs the existing bone inventory and `aflab_homology`.

```powershell
uv pip install --python .venv/Scripts/python.exe shapely==2.1.2 libigl==2.6.3
.venv/Scripts/python.exe experiments/sheet_simplification/simplify_sheet.py original.ma simplified.ma --tolerance 0.05
```

Supply `--diagonal` in source coordinate units to reproduce a bone-relative tolerance. The CLI defaults to the sheet bounding box when no bone diagonal is supplied. To regenerate the published comparison, run `sheet_benchmark.py WORK CASE` for `pelvis`, `scapula`, `bent_plate` and `ring`, then `current_publish.py WORK`.

The separation of contraction cost, placement and admissibility follows the approach described in CGAL’s surface simplification manual. The lab implements its own non-manifold sheet operations and radius checks. [CGAL surface mesh simplification](https://doc.cgal.org/latest/Surface_mesh_simplification/)
