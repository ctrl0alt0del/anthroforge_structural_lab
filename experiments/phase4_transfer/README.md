# Transfer the final Phase 3 structures to Phase 4

## Retest the current editor sheets at 5%

The [current retest](../../docs/phase4-transfer.html#sheet-retest) compares the editor's uncut, patch-guided 5% MATTopo sheets against the 0% extractions. Each bone uses an identical 216-sample grid and the editor's continuous medial reconstruction at both settings. Frozen Phase 2 source labels transfer to the skin through the editor. The wall screen uses the same three-corner pairing, facing-area denominator and triangle-intersection checker as the earlier transfer. Both reduced reconstructions failed the necessary physical gates before the full UV or solid edit screen. The runner also replays the original skins, checks any 1D region on each restored input, and reruns the original CGAL graph and compact controls.

The supplemental native-sheet experiment splits the 5% medial triangles with the existing disk partitioner, orients each chart consistently, and evaluates all three UV maps in original and rotated poses. Every triangle occurs once. The local screen counts folds, collapses and planar intersections, and requires aligned UV error below 0.001. For passing uniform charts the original Phase 4 bend displaces the chart interior with its rim pinned. The test applies each displacement and its reverse separately to the full indexed medial mesh and counts crossings. A two-sided pass requires peak movement above the existing 1e-9 threshold and zero crossing pairs in both directions. This measures bending of the sheet alone. The test does not construct an edited volume or assign thickness at the junctions.

Run from the repository root in the lab environment with the Release intersection checker. The publisher checks both runs row for row, verifies the source wall controls and routed curve/compact controls against the previous archive, and checks equal grids for 0% and 5%. Figures come from the measured candidate masks and the actual medial triangles. The three [experiment matrices](../../benchmarks/phase4-sheet-5pct) include the original/reduced medial hashes, restored geometry and label-array hashes, all guide and compact controls, and per-chart UV and bend results.

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:VTK_SMP_MAX_THREADS='2'
python tools/inventory.py verify --require-all
foreach ($run in 'runs/phase4-sheet-5pct/first','runs/phase4-sheet-5pct/replay') {
    foreach ($bone in 'pelvis','scapula','rib','femur') {
        python experiments/phase4_transfer/sheet_retest.py $run $bone
    }
}
python experiments/phase4_transfer/publish_retest.py runs/phase4-sheet-5pct/first runs/phase4-sheet-5pct/replay benchmarks/phase4-sheet-5pct
python -c "import sys; from pathlib import Path; sys.path.insert(0,'experiments/phase4_transfer'); from publish import web; web(Path('benchmarks/phase4-transfer'),Path('docs/phase4-transfer.html'))"
python tools/inventory.py verify --require-all
~~~

## Earlier seven-method transfer

This comparison keeps the [Phase 4 protocol and thresholds](../phase4/README.md) fixed and runs the complete [Phase 3 matrix](../../benchmarks/structural-simplification/sweep.csv). There are 28 settings per bone in each of two arms. The controls are the original graph with the final dimensions, the original source skin with the final dimensions, and the original medial solid reconstructed on the same grid as the simplified solids. The initial Phase 4 archive still documents its historical face classifications.

## Inputs and measurements

- Check the Phase 3 archive hashes and exact equality of the final source-face dimension, region, patch and centre indices. Load full-precision geometry and both correspondence directions from the published archives. E07 prunes terminal branches, E08 scores radius, E09 surface coverage, E10 scale-axis persistence through growth, E11 scale persistence for contractions, E12 removal cost, and E13 their combined score.
- For a curve, transport the archived CGAL vertex ownership through each output’s original-to-output mapping. For the small MATTopo hip region, source vertices take their nearest original MATTopo centre because the mesh archive supplies face-centre ownership rather than a CGAL vertex map. Original vertices pruned from a guide retain destination −1. They contribute zero guide coverage. A new scale-axis ball has no curve correspondence. Only retained free edges can carry a guide. Votes use one third of the source triangle area per corner. Nodes with incident edges and no owned area use the existing nearest-source-face rule.
- Apply the unchanged Phase 4 branch and longest-tree policies in two rigid poses. Use the original skin for cutting 32-sample sections and measure both the unedited and widened lofts. Report source coverage, faults, rejected paths, baseline and edited crossings, and the full curve screen. Recompute the compact femoral region in two poses with the original 10% size edit. Its inputs are independent of the reduced medial geometry.
- For sheets, repeat the facing direction and three-corner opposite-wall algorithm on the original skin. Reconstruct **every** reduced medial solid and its original baseline at 216 samples per diagonal in a common PCA frame spanning the full sweep. Use marching cubes, orient the skin outward and verify its voxel IoU against the frozen Phase 3 measurement. The shared grid matters for first-hit ties near voxel edges. Transfer source region IDs by nearest original triangle to reconstructed face centroids. The scapula has one source region. Count incidence defects on a non-watertight reconstructed input and retain the result. Compare within a representation because surface tessellation affects triangle-pair counts.
- Measure the fraction of the candidate facing area with three supported corners and count physical crossings on the connected middle triangles. A failure of either necessary criterion rules out all three UV solvers before a bend or thickness edit. The accepted criteria are 80% coverage and zero physical crossings. For the scapula partition, run the same solver on the unchanged skin separately over the two-patch selection and its complement. Recompute each part’s principal direction and require each hit to end in that part. No cap or detached bone is generated.
- The four illustrated lofts are rebuilt from the measured frames and actual sections. The native triangle checker reports crossings within each single path and on the assembled loft. Subtraction isolates cross-path intersections. The overlay shows a bounded sample of reported triangles. The CSV contains full counts.

## Reproduce

Use the lab Python environment and the Release intersection executable, working from the repository root. Paths in the example designate fresh local run directories. The publication step verifies the full independent curve and compact replay, the original and all E09 reconstructed-sheet replays, the original sheet baselines against the historical archive, and all 224 Phase 3 model identifiers.

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:VTK_SMP_MAX_THREADS='2'
python tools/inventory.py verify --require-all
foreach ($bone in 'rib','femur','pelvis') {
    foreach ($run in 'runs/transfer-a','runs/transfer-b') {
        python experiments/phase4_transfer/guide_transfer.py $run $bone
    }
}
foreach ($bone in 'scapula','pelvis') {
    python experiments/phase4_transfer/sheet_transfer.py runs/transfer-a $bone source
    python experiments/phase4_transfer/sheet_transfer.py runs/transfer-a $bone original E07 E08 E09 E10 E11 E12 E13
    python experiments/phase4_transfer/sheet_transfer.py runs/transfer-b $bone original E09
}
python experiments/phase4_transfer/loft_evidence.py runs/transfer-a
python experiments/phase4_transfer/publish.py runs/transfer-a runs/transfer-a runs/transfer-b runs/transfer-results runs/transfer-results/atlas.html
python tools/inventory.py verify --require-all
~~~

The sheet jobs can also run in separate method groups. Each job uses the frame covering the entire sweep. The published CSVs and figure are in [phase4-transfer](../../benchmarks/phase4-transfer). Geometry generation uses the lab’s existing SciPy, VTK, trimesh, scikit-image and NumPy stack. Intersection counts come from the project’s double-precision triangle checker. This measures geometric feasibility on four specimens. It establishes neither a production-safe edit nor an anatomical validation cohort.
