# Reproduce the dimensional classification comparison (current Phase 2)

The [protocol](protocol.json) defines E14–E19 and the provisional acceptance checks. The [report](../../docs/phase3-results.md) and [self-contained atlas](../../docs/phase3-results.html) compare their outputs. Use the project Python environment and the Phase 1 dependency versions. Run from the repository root. The upstream SDF package used Ubuntu 22.04 CGAL 5.4, GCC with C++17, GMP and MPFR in the project WSL distribution. CGAL's Surface Mesh Segmentation package is GPL-3.0-or-later or commercial. The helper is a separate research executable. [CGAL package and defaults](https://doc.cgal.org/5.4/Surface_mesh_segmentation/index.html)

## Current anatomical run

Use the original CGAL graphs for rib and femur and the original thinned MATTopo exports for the hip bone and scapula. Verify the source, medial and native patch archives. At both grids use the original E17 rule, radius 0.16 of the bounding-box diagonal, and nearest-centre assignment. CGAL radii are the archived nonnegative interior distances to the original boundary. CGAL SDF patches come from the same immutable surface used in the earlier study. Vote by face area and join adjacent equal-dimension patches. No bone name enters the scoring function. [Current matrix](../../benchmarks/dimensional-classification/metrics.csv) · [Recorded software and inputs](../../benchmarks/dimensional-classification/manifest.json)

Run from the lab root in its Python environment, supplying fresh output directories.

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
python experiments/phase3/routed_run.py runs/anatomy-nominal
python experiments/phase3/routed_run.py runs/anatomy-replay
python experiments/phase3/routed_publish.py runs/anatomy-nominal runs/anatomy-replay runs/anatomy-verified
~~~

The publisher checks all face arrays and case tables before writing the archive and patch votes. `E17` and `E17_check` are initial face labels. `dimension` and `dimension_check` are patch-voted labels. `region` gives the nominal connected-component ID and `segments` retains each native CGAL patch ID. `centre_index` points into the selected original medial file recorded in the manifest. The four published cases are in `benchmarks/dimensional-classification`. Controls and the frozen Phase 4 replay retain their earlier inputs.

## Original six-method run and replay

The classifier reads the archived Phase 1 MATTopo and CGAL originals directly, verifies each against the recorded input digest and stores it under the fresh run’s `originals/` directory. Run this step before simplification. The eight original benchmark OBJ files are tracked. The analytical sphere and surface of revolution add independent compact and mixed controls with explicitly supplied centre generators. The archives retain the asset transform and original input identities. Commands below require fresh destination directories. The experiment does not write to the source inventory. [Phase 1 archives](../phase1/README.md) · [Anatomical source licence](../../inventory/ATTRIBUTION.md)

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
python tools/inventory.py verify --require-all
python experiments/phase3/controls.py runs/p3-controls
wsl -d AFStructuralLab -- bash experiments/phase3/run_sdf.sh runs/p3-sdf-a runs/p3-controls
wsl -d AFStructuralLab -- bash experiments/phase3/run_sdf.sh runs/p3-sdf-b runs/p3-controls
python experiments/phase3/run.py runs/p3-sdf-a runs/p3-controls runs/p3-labels-a
python experiments/phase3/run.py runs/p3-sdf-b runs/p3-controls runs/p3-labels-b
python experiments/phase3/midsurface.py runs/p3-mid
python experiments/phase3/report.py runs/p3-labels-a runs/p3-labels-b runs/p3-mid runs/p3-report
python -m unittest discover -s tests -p test_phase3.py
python tools/inventory.py verify --require-all
~~~

The report command compares every saved array across its two input runs, including missing values, and checks both CSVs byte-for-byte before publishing. By default the offline atlas is written below its fresh output directory. An explicit `--html` selects the publication path. Pass `--current runs/anatomy-verified` to render that fresh four-bone replay beside the historical comparison. The four generated anatomical labels use the archived source face order. Rejoin the native CGAL triangle results by vertex IDs. Each case in the manifest records surface, medial and native SDF input hashes, number of faces and centres, convergence, and Python classification/evaluation wall time. The CGAL compile, SDF run and atlas rendering are outside that wall time. Peak memory was not recorded.

## Inputs and scores

E14 assigns highest incident dimension from the original thinned MATTopo mesh. The same incidence check on each CGAL graph supplies a reference. Dense uniform volume samples come from VTK's stencil of the original triangle surface on grids with pitches of D/160 and D/208, where D is the bounding-box diagonal. The second grid origin has an additional half-cell offset. E15, E16 and E17 gather Euclidean ball neighborhoods at the medial centres. Fewer than 12 occupied samples leaves a scale unavailable. Each source face receives the scores of the centre nearest its centroid. This correspondence may cross a nearby fold. No anatomical landmarks enter the classifier.

For ascending local standard deviations a, b, c, compact, sweep and plate scores are a/c, (c−b)/c, and (b−a)/c. E15 uses radius 0.08D. E16 minimizes dimensional entropy across 0.04D, 0.08D and 0.16D. E17 applies the same relative gaps to sorted 5th-to-95th-percentile spans along the local covariance axes at 0.16D. The smallest span is capped by twice the medial radius. A compact score describes an isotropic local volume. Its primitive centre is the 0D structural label. [Multiscale dimensionality method](https://isprs-archives.copernicus.org/articles/XXXVIII-5-W12/97/)

E18 runs CGAL's postprocessed Shape Diameter Function on each original triangle, then connected segmentation with five clusters and smoothing 0.26. Surface-area-weighted E15 score means name the connected patches. CGAL segment IDs and dimensional labels are preserved separately. E19 averages E14, E16, E17 and E18 scores with weights 0.10, 0.45, 0.30 and 0.15, renormalizing over available scores. A Potts term of 0.18 per equal-label adjacent face pair favors spatial agreement. Deterministic independent colour groups accept strictly improving changes until stable or 50 sweeps. Both runs converged on every case and grid.

## Evidence

The atlas uses the same visible source-face ID render for the display image and the pixel-to-region map. A surface click outlines the connected component and compares the predicted guide dimension at the same pixel in both methods. The region selector uses the `region` and integer `dimension` in the region table (0 point, 1 curve, 2 sheet, −1 unresolved). The reference surface, evaluation masks, native SDF patches and scale choices have separate diagnostic views. The guide illustration uses the actual centre, centreline and generating sheet of the synthetic controls.

The [60-row matrix](../../benchmarks/phase3/metrics.csv) stores class area, largest connected class region, area-weighted mean medial diameter as a fraction of the diagonal, coverage, fragmentation, grid agreement, boundary movement and individual pass flags. The [zone table](../../benchmarks/phase3/zones.csv) gives correct area and the portion in a single globally connected correct region. The exploratory femoral head cap is reported separately from the shaft screen. The [region table](../../benchmarks/phase3/regions.csv) gives region ID, area, extent, diameter and neighboring region IDs for each specimen and method. Region IDs are local to each label map. Original input topology and geometry are preserved because this phase labels faces without editing them.

In the [label archive](../../benchmarks/phase3/face-labels.zip), arrays E14 through E19 are nominal source-face labels with 0 compact, 1 sweep, 2 plate and −1 unavailable. Keys ending in `_check` use the second grid. `centre_index` maps faces to medial vertices. `pca` and `pca_check` have shape (centres, three radii, three scores), and `scales` indexes the chosen radius. `sdf` and `segments` store native CGAL outputs. The three midpoint archives contain accepted 3D points, their starting face indices and distances to the original unthinned MATTopo triangle set. Midpoints are point samples of opposing wall pairs. Their reverse synthetic error uses nearest-point coverage at equal sample counts. [Manifest and archive checksum](../../benchmarks/phase3/manifest.json)
