# Structural mesh decomposition — research roadmap

The [rim and junction reconstruction](rim-network.html) tests how far the extracted sheets can be reduced by removing supported side sheets, straightening long curves and refitting patch interiors. The comparison measures the resulting loss of coverage from three views.

The [enclosing-boundary comparison](sheet-enclosure.html) tests the tradeoff between face count, projected enclosure and 3D shape fidelity on both original MATTopo sheets.

[Phase 3.1](phase3-1.html) tests tolerance-driven simplification of the original extracted sheets before intrinsic parameterization. The [experiment matrix](../benchmarks/phase3-1/matrix.csv) includes both routed sheet inputs, four research approaches, a combined control and the previous E11 result.

This roadmap consolidates the original eight-phase research plan into a portable Markdown document and reconciles its status with the measured Phase 0 and Phase 1 results. Expected outputs are hypotheses for evaluation, never anatomical rules supplied to the extractor.

## Objective

Recover a low-complexity, editable mathematical construction from an arbitrary solid mesh. Discover intrinsic 0D compact volumes, 1D curved sweeps and 2D curved sheets; retain significant holes, connections, curvature and thickness. Suppress insignificant protrusions while retaining important thin features such as a long ridge. Seek stability under rotation, scale, triangulation, sampling and modest perturbations. Eventually generate AnthroForge Structure Control Primitives (SCPs) and a connected primitive graph rather than only a curve skeleton.

Research sequence: immutable source → validated controlled sampling → mixed-dimensional medial complex → dimensional classification → region-guided structural simplification → intrinsic parameterization → primitive fitting → connected SCP graph → reconstruction/optimization. Use curves/sheets/compact regions locally rather than forcing a global dimension. Compare candidates rather than prematurely committing to one algorithm.

Numbered experiment folders, benchmark archives and report filenames retain their historical paths. E14–E19 belong to current Phase 2. E07–E13 are the earlier unguided baseline for current Phase 3. The published Phase 4 results used the original classified geometry.

## Inventory and evaluation hypotheses

All four anatomy meshes are BodyParts3D mirror STLs with pinned provenance in `inventory/bodyparts3d_sources.json` and attribution in `inventory/ATTRIBUTION.md`. `pelvis` means a single right os coxae, not the complete pelvic assembly.

| ID | Specimen | Expected coarse representation | Critical evaluation features |
|---|---|---|---|
| rib | Right fifth rib, FMA8066 | One curved sweep | Longitudinal curvature, variable width/height/twist, insignificant terminal protrusions |
| femur | Right femur, FMA24474 | Dominant shaft curve plus terminal volumes and/or secondary sweeps | Neck orientation, head, condyles, smooth dimensional transitions |
| scapula | Right scapula, FMA13395 | Bent polygonal plate with optional significant additional sheets/curves/volumes | Plate curvature, boundary, variable thickness, scapular spine, acromion, coracoid, glenoid region |
| pelvis | Right hip bone, FMA16586 | Curved iliac surface plus arch paths and compact regions | Obturator foramen, pubic/ischial paths, acetabular concavity, sheet–curve transitions; no bridges |

Controls: curved tube, bent plate, branching tube, ring. Their generating geometry is known, but the supplied indicative radii/centre structures are not necessarily exact maximal-sphere medial axes. Target solid Betti numbers [1,0,0] for all except pelvis and ring [1,1,0]; distinguish solid homology from boundary-surface homology. The atlas is one specimen per anatomical class, not evidence of population-wide generalization.

## Phase 0 — Benchmark preparation (complete for initial inventory)

Deliverable: immutable source inventory, derived variant generator, normalization/inverse transforms, validation, runner, metrics and actual visualization. `benchmarks/phase0-v2` is the accepted baseline, 96 meshes (8 specimens × 12 variants), all passed the final acceptance audit, including expected openings on intentionally damaged inputs. Preserve previous failures under `benchmarks/history`.

Variants: baseline, isotropic remesh, decimated, subdivided, rotated, rescaled, low/high noise, small/large geodesic-neighborhood bumps, smoothed, damaged/open. See the dataset manifest for exact names and parameters. Validate winding, degeneracy, component counts, manifoldness, expected topology, intersection diagnostics, fidelity, file checksums and perturbation magnitudes. Approximate remesher and floating-point intersection checker are not certified geometry predicates. See `docs/phase0.md` and `acceptance.json` for measured thresholds. Structural acceptance thresholds remain provisional.

## Phase 1 — Raw structural extraction (comparison complete)

The [decision report](phase1-decision.md) evaluates eight baseline specimens, the 26 historical CPU runs, 32 matched-site controls, and raw and thinned upstream outputs. The [matrix](../benchmarks/phase1-matrix.csv) records E01–E06 for each specimen. Official CGAL graphs and 70 meso-skeleton stages, sampled Voronoi, MATTopo, Q-MAT and MATFP all have measured dispositions.

MATTopo qualifies as the primary medial-sheet research candidate on seven primary cases. The raw scapula was recovered using batched GPU transfers. Upstream thinning failed on that tessellation and passed on a second tetrahedralization of the identical boundary. The surface-error, thickness, reconstruction, localized openings and topology measurements remain separate. Q-MAT+ has no measured release in this comparison. See the [reproduction guide](../experiments/phase1/README.md) for versions, patches, commands, archives and hardware.

## Phase 2 — Dimensional classification

Use the selected CGAL curve graphs for rib and femur and the selected MATTopo medial meshes for pelvis and scapula. The four-bone rerun recovered one compact femoral region and one shaft region. [Four-bone results and limits](phase3-results.md#current-four-bone-result) · [Current matrix](../benchmarks/dimensional-classification/metrics.csv)

Classify the original solid before removing features. E17 gives each face an initial guide dimension. Vote by surface area inside each native CGAL shape-diameter patch, then join adjacent faces of equal dimension. Carry both the connected region IDs and the original patch IDs into Phase 3. Adjacent plate-like features can require separate treatment.

E14–E19 ran on the eight original specimens and two analytic controls. Thickness-to-extent ratios passed six of eight original screens. The combined rule passed three and misclassified the ring and most of the branching tube. The scapular body and upper iliac wing generally received plate labels, with excess fragmentation on both specimens. [Results](phase3-results.md) · [Atlas](phase3-results.html) · [Experiment matrix](../benchmarks/phase3/metrics.csv)

| ID | Experiment |
|---|---|
| E14 | Medial complex connectivity-based classification |
| E15 | Local PCA of volumetric samples |
| E16 | Multiscale PCA |
| E17 | Local thickness-to-extent ratios |
| E18 | Shape Diameter Function segmentation |
| E19 | Combined classification with spatial regularization |

Identify coherent 0D compact, 1D sweep and 2D plate regions, with stable transitions. Local PCA must be evaluated at multiple scales: a curved tube may appear sheet-like at large scale, a plate compact at tiny scale. Avoid many tiny alternating regions. Compare region extent, continuity, medial connectivity, coverage and local thickness; investigate whether mid-surface extraction better describes plate bodies than raw MAT. Gate: meaningful segmentation on synthetic controls and all bones, especially scapular body and iliac wing, without semantic hardcoding.

## Phase 3 — Structural simplification and feature rejection

E07–E13 were run on the four routed bones with the final Phase 2 dimensional regions, and again with their native candidate patches retained as additional constraints. All 224 outputs reproduced. The seeded two-patch scapula candidate achieved 82.76% area IoU with the editor selection. The seven global simplifiers did not selectively excise the acromion. Half-budget sheet crossings remain. [Phase 3 report](structural-simplification.md) · [Atlas](structural-simplification.html) · [Measured matrix](../benchmarks/structural-simplification/sweep.csv)

Use the Phase 2 dimensions and boundaries when deciding which features to keep, separate or remove. A 0D region has a centre and bulk to preserve. For a 1D region measure the source area supported by each branch and retain significant arms and loops. For a 2D region compare each protrusion with the local sheet, its attachment and thickness. Keep a significant attached feature as a separate part when an edit calls for it. A shared dimension alone cannot decide feature importance.

The seven E07–E13 experiments ran before dimensional guidance was available and serve as the unguided comparison. The combined 50% MATTopo result preserved both openings and the controlled ridge, failed seven informative small bumps, and passed the full baseline fidelity test only on the ring. The remaining experiment on the scapula bump had insufficient original contrast. [Unguided simplification results](phase2-results.md) · [E07–E13 matrix](../benchmarks/phase2-matrix.csv)

| ID | Experiment |
|---|---|
| E07 | Branch length |
| E08 | Relative medial radius |
| E09 | Original surface coverage |
| E10 | Scale Axis Transform (SAT) |
| E11 | Persistence across abstraction levels |
| E12 | Reconstruction error after feature removal |
| E13 | Combined significance score |

Compare each strategy independently before combining them. Investigate Q-MAT/Q-MAT+ and structural MAT-style correspondence-aware simplification. A small-volume feature can be significant if it represents a coherent long ridge. Preserve raw outputs, record Pareto curves of complexity vs geometry and topology, and distinguish user abstraction level from meshing density. Use small and large artificial bumps and independently constructed meaningful feature-removal controls (the measured control removes a long ridge from a synthetic plate). Insignificant perturbations should not change the dominant primitive structure; significant changes should. Preserve the pelvis/ring tunnel. Gate: repeatable topology-aware reduction with robust rejection of small bumps and retention of significant thin structures; establish measured tolerances before declaring success.

The paired Phase 4 experiment below compares the same solver on original and simplified inputs. Preserve source correspondence, check retained area, important arms, openings and interfaces, and measure section faults, coverage and intersections before and after the test edit. The [scapula boundary experiment](phase4-results.md#can-patch-boundaries-help-simplification) isolates boundary guidance on the original mesh.

## Phase 4 — Intrinsic axial parameterization (experiments run, whole-inventory acceptance failed)

The four-bone paired transfer study ran all 224 Phase 3 outputs. Short-branch pruning qualified the rib under the ordinary branch policy. Simplification did not qualify the femoral shaft or either plate, including a separate check of the scapular blade and the isolated two-patch acromion selection. [Measured comparison](phase4-transfer.html) · [Downstream results](phase4-results.md#does-the-final-phase-3-improve-phase-4)

Phase 4 used the settled E17 area vote within native CGAL patches, including the whole-scapula 2D label. On 15 connected regions across ten specimens, the straight-through graph policy passed five local region screens. The longest tree path added a passing anatomical rib. All three sheet solvers passed on the bent plate. On the scapula the uniform circular map had zero local folds, while its physical middle surface crossed itself. Branch junctions and mixed-region attachments remain unqualified. [Results](phase4-results.md) · [Editable atlas](phase4-results.html) · [Region matrix](../benchmarks/phase4/regions.csv)

Recover intrinsic coordinates, not world XYZ. Curves: arclength parameter, stable spline fitting and rotation-minimizing frames, variable cross-section contour/width/height/twist. Sheets: compare harmonic parameterization, Laplace–Beltrami eigenfunctions, boundary-constrained parameterization; recover curved 2D domain, boundary loops, principal bending directions and local thickness. Compact regions: fit local principal axes or an appropriate volumetric parameterization. Allow coordinate ambiguities, multiple charts and loop seams rather than assuming a unique canonical axis. Investigate Reeb graphs if useful for loops and intrinsic paths. Gate: stable, reproducible coordinates that permit editable reconstruction and do not introduce artificial bridges or parameterization foldovers.

## Phase 5 — Primitive fitting (four-bone experiment run)

The [primitive fitting comparison](phase5-results.html) covers 38 measured candidates and one unavailable regional sweep. The rib sweep and compact femoral head passed the declared local edit and geometric screen. The shaft, scapula and both hip regions remain open. The [editor](http://127.0.0.1:63372/?phase=fit&specimen=rib) evaluates and edits the fitted primitives, including failed candidates. The whole-inventory and mixed-attachment goals remain open. [Protocol](../experiments/phase5/README.md) · [Matrix](../benchmarks/phase5/matrix.csv)

Candidate dictionary: ellipsoid, superellipsoid, curve sweep (control points plus cross-section profiles), curved n-gon plate (boundary vertices, bend field, thickness), trimmed surface (surface parameters and boundary loops). For each detected region fit all suitable candidates and select the simplest that meets requested geometric and structural tolerances. Compare triangles, quadrilaterals and higher-order polygon domains rather than preselecting a trapezoid for scapula. Preserve connections and correspondences; model interfaces between primitives. A sheet may use S(u,v) over a polygon domain and local thickness offsets along its normal, provided boundary closure and non-self-intersection are checked. Gate: low-parameter editable primitives with meaningful structure across the inventory.

## Phase 6 — Reconstruction and optimization (planned)

Reconstruct solid/surface geometry from the raw medial representation and fitted primitives separately to localize error. Balance geometric error, parameter/primitive complexity, smoothness and structural error; treat significant topology changes as hard constraints initially. Explore merge, split, adjust and remove operations; report complexity–fidelity curves instead of selecting arbitrary weights without evidence. Check manifoldness, inversion, self-intersection, connectivity and junction quality. Gate: reconstruction within agreed global and local tolerances while retaining significant openings, shapes and connections.

## Phase 7 — Robustness and regression (planned)

Run selected methods/configurations across the full variant suite. Compare canonicalized output under rigid transforms and scaling, triangulation/site distribution, noise, protrusions, smoothing and damage handling. Report structural/parameter stability, topology and reconstruction regression; explicitly separate allowed rejection of invalid inputs from failure on valid specimens. Add independent specimens and non-anatomical holdout shapes before claiming universal behavior. Gate: documented automated regression suite with reproducible output and explicit limits of generalization.

## Common measurements and acceptance hypotheses

Use symmetric sampled Chamfer/surface distances (define convention), P95 and sampled Hausdorff estimates, local thickness error normalized to local scale, volumetric IoU, solid Betti numbers and loop localization, primitive/parameter count, branch/region stability, correspondence coverage, processing time and peak memory. Normalize units/transforms and preserve raw values. Do not call a sampled Hausdorff estimate exact. Compare reconstruction error against both global scale and local thickness (the thin scapula can fail despite small global error). Measure extraction and primitive fitting separately.

- Rib: dominant continuous curved path, preserved curvature and recoverable cross-sections, no insignificant branches, stable under remeshing.
- Femur: dominant shaft axis, retained neck orientation, head/condylar volumes, coherent transitions and no needless branches.
- Scapula: dominant surface, recoverable polygonal boundary, preserved plate curvature/thickness, significant spine/processes distinguishable at medium abstraction, minor protrusions ignored, stable intrinsic surface coordinates.
- Pelvis: curved iliac wing, recoverable pubic/ischial paths, preserved obturator foramen and acetabular concavity within tolerance, coherent curve/sheet connections, no artificial bridges.

## Reference starting points

- CGAL mean curvature flow skeletonization: https://doc.cgal.org/latest/Surface_mesh_skeletonization/index.html
- cMCF (Kazhdan, Solomon, Ben-Chen, 2012): https://mirelabc.github.io/publications/cmcf.pdf
- Amenta, Choi, Kolluri (2001), power crust / unions of balls / MAT: https://doi.org/10.1016/S0925-7721(01)00017-7
- MATTopo: https://github.com/ningnawang/MATTopo
- fTetWild: https://github.com/wildmeshing/fTetWild
- Q-MAT: https://binwangthss.github.io/qmat/qmat.html
- MATFP: https://github.com/ningnawang/MATFP
- Structural MAT: https://arxiv.org/abs/2605.02302 (candidate reference from original plan; verify applicability and implementation availability before relying on it)
- Investigate Scale Axis Transform and Discrete Scale Axis Representations for 3D Geometry; Shape Diameter Function and mid-surface extraction research during the relevant phases. Pin the actual papers/implementations consulted when executing experiments.

See `research.md` for the run contract, `phase0.md`/`phase1.md` for measurements, `mattopo.md` for local CUDA setup and `handoff.md` for immediate tasks. No new measurements are implied by this roadmap.
