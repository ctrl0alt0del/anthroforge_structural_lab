# Phase 2 · Structural simplification

Phase 2 asks which parts of a medial representation can be removed while retaining the shape. **E07 found that length alone can remove a tiny extra CGAL branch, but it also removes short branches that contribute substantially to volume.** Across the eight thinned MATTopo baselines, the rule found zero eligible terminal branches. This gives a starting point for testing rules that can assess sheets. [Experiment matrix](../benchmarks/phase2-matrix.csv)

## E07 · Terminal branch length

We tested eight specimens using each archived CGAL graph, raw MATTopo complex and thinned MATTopo mesh. Two additional CGAL graphs came from the small- and large-bump variants of the synthetic Y. Each of these 26 inputs was evaluated at five cutoffs (0%, 1%, 3%, 5%, 10% of its reference bounding-box diagonal), giving 130 settings and 39 distinct geometries within the cases. A second execution reproduced all 39 geometry hashes and their measurements. These exploratory levels give a complexity–fidelity curve. [Measurements at both grid resolutions](../benchmarks/phase2-e07/summary.csv)

| Input | Effect at the 10% cutoff | Volume IoU before → after |
|---|---|---|
| CGAL femur | Removed two branches, 5.93% and 6.91% of the diagonal, containing 20 of 151 graph vertices | 38.78% → 30.31% |
| CGAL scapula | Removed 10 of 13 terminal branches, containing 91 of 373 vertices | 19.37% → 17.14% |
| CGAL rib | Removed one branch, containing 3 of 197 vertices | 46.11% → 45.95% |
| CGAL synthetic Y | Removed one extra tip at the 1% cutoff. All three generating tips still had distinct matches | 93.699% → 93.695% |
| Repaired raw MATTopo scapula | Removed two terminal vertices from 2,384. All 6,724 raw sheet triangles remained | 96.27% → 96.27% |
| Repaired thinned MATTopo scapula | Zero eligible branches. All 2,378 vertices and 4,831 sheet triangles remained | 96.26% → 96.26% |

![CGAL femur and scapula graphs with removed branches highlighted and volume overlap plotted against vertices removed](../benchmarks/phase2-e07/branch-length.png)

On raw MATTopo outputs the 10% cutoff removed 35 vertices in total, including 30 on the synthetic Y. The thinned outputs had zero eligible branches across all eight specimens. This rule only operates on free edges. The scapula blade and its sheet-supported features therefore receive no simplification from E07.

**Perturbation control.** The baseline Y graph had a fourth terminal branch just 0.28% of the input diagonal long. At 1% the three retained endpoints matched the three distinct generating endpoints within 1.31% of the diagonal. The small- and large-bump graphs already had three endpoints before pruning, with maximum matching distances of 0.96% and 0.93%. The two bumps did not create a new CGAL branch to remove. This tests stability of the three arms on one control. Rejection of surface bumps in general remains open. [Per-tip distances](../benchmarks/phase2-e07/branch-tips.csv) · [Variant extraction evidence](../benchmarks/phase2-e07/branch-controls.zip)

**Topology and fidelity.** Every setting retained the input medial complex’s Betti numbers. The CGAL femur also retained its reconstructed solid topology while losing 8.47 percentage points of volume overlap. On the thinned MATTopo meshes, the ring and pelvis each kept one tunnel, with projected opening coverage of 99.7% and 100% on the finer grid. Raw MATTopo homology is for the exported vertex–edge–face complex. Its triangles can bound filled input tetrahedra, so its second Betti number does not count cavities in the bone. Chord error, surface distance, voxel topology and opening coverage are separate columns in the measurements.

## Method and provenance

A candidate runs along free edges from a degree-one tip to its first junction or sheet vertex. Its length is the sum of Euclidean edge lengths in the aligned benchmark frame. The filter measures all candidates on the unpruned input, removes those at or below the cutoff in one pass, and keeps their attachment vertices. A free-standing end-to-end curve, isolated point, junction-to-junction path, sheet and cycle remain intact. A zero cutoff reuses the archived input bytes. This implementation extends the lab’s existing chain traversal with sheet attachment points. The literature distinguishes endpoint-to-junction chains in a similar way. [Implementation](../tools/phase2_branches.py) · [3D curve-skeleton chain decomposition](https://graphics.cs.uh.edu/wp-content/papers/2020/2020-CGF-SkeletonExtraction.pdf)

The MATTopo inputs for scapula, femur and ring are the repaired primary-tetrahedralization runs. The other five use the archived Phase 1 quality-tetrahedralization runs. Each before/after comparison uses one fixed input. CGAL uses its archived graph and nearest-boundary radii. Volume is the Phase 1 interpolated-ball evaluation of that representation. The two resolutions are 144 and 216 samples per PCA-frame bounding-box diagonal. The table uses 216. This experiment measures removal cost and provides no interactive-edit timing. [Raw and repaired provenance](../benchmarks/mattopo-power-clip/results.json) · [Run manifests and derived meshes](../benchmarks/phase2-e07/results.zip)

## Reproduce

From the repository root, install the Phase 1 Python dependencies and build the lab homology executable. The runner reads inputs directly from the tracked ZIPs and requires a new output directory. On Windows use `build/Release/aflab_homology.exe`; on a single-configuration Linux build use `build/aflab_homology`.

```sh
python tools/phase1_verify.py
python tools/phase2_e07.py runs/e07-replay --homology build/Release/aflab_homology.exe --jobs 3
python tools/phase2_e07_report.py runs/e07-replay runs/e07-report
```

Each case record contains the source archive member and hashes, ordered original vertex IDs for each candidate (tip to attachment), normalized lengths, surviving geometry hash, and both measurement grids. The result ZIP includes the derived meshes and run records. A level referencing `original.ma` uses the exact Phase 1 or bump-control archive member identified in its record.

To regenerate the two additional inputs on the Phase 1 Linux toolchain, use the pinned CGAL extractor and a fresh run directory. The recorded controls include final point assignments and extraction logs.

```sh
for variant in bump_small bump_large; do
  dir="runs/e07-new-controls/$variant"
  mkdir -p "$dir"
  src="benchmarks/phase0-v2/meshes/branch/$variant.obj"
  /opt/aflab/cgal-build/aflab_cgal "$src" "$dir"
  python tools/phase1_cgal_results.py "$src" "$dir"
done
```

## Remaining work

E08 tests relative medial radius independently. E09–E12 test surface coverage, scale-axis filtering, persistence and reconstruction impact. E13 combines signals after those individual comparisons. Phase 2 acceptance also needs a sheet-feature removal control, localized fidelity checks for significant thin features, and evidence distinguishing small protrusions from meaningful ones on more than the synthetic Y. The CGAL/MATTopo user-facing selector remains a design proposal.
