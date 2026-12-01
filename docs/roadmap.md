# Structural mesh decomposition — research roadmap

This roadmap consolidates the original eight-phase research plan into a portable Markdown document and reconciles its status with the measured Phase 0 and Phase 1 results. Expected outputs are hypotheses for evaluation, never anatomical rules supplied to the extractor.

## Objective

Recover a low-complexity, editable mathematical construction from an arbitrary solid mesh. Discover intrinsic 0D compact volumes, 1D curved sweeps and 2D curved sheets; retain significant holes, connections, curvature and thickness. Suppress insignificant protrusions while retaining important thin features such as a long ridge. Seek stability under rotation, scale, triangulation, sampling and modest perturbations. Eventually generate AnthroForge Structure Control Primitives (SCPs) and a connected primitive graph rather than only a curve skeleton.

Proposed (not finalized) pipeline: immutable source → validated controlled sampling → mixed-dimensional medial complex → multiscale topology-aware significance filtering → dimensional segmentation → intrinsic parameterization → primitive fitting → connected SCP graph → reconstruction/optimization. Use curves/sheets/compact regions locally rather than forcing a global dimension. Compare candidates rather than prematurely committing to one algorithm.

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

## Phase 1 — Raw structural extraction (in progress)

Run the same algorithm/configuration over four anatomical and four synthetic baseline inputs, retaining raw outputs before pruning. First baseline comparison has 26 completed CPU proxy/approximation runs (16 original, 10 remeshed). Official implementations remain pending as recorded in `benchmarks/phase1-matrix.csv`.

| ID | Experiment | Current status |
|---|---|---|
| E01 | Official CGAL mean curvature flow curve skeletonization | Independent cMCF+graph proxy executed; official pending |
| E02 | Official CGAL intermediate meso-skeletons | Independent cMCF stages and opposing-surface analysis executed; official pending |
| E03 | Raw medial axis | Interior sampled Voronoi approximation executed; not certified MAT |
| E04 | MATTopo topology-preserving mixed-dimensional medial extraction | Pending CUDA/tetrahedralization setup |
| E05 | Q-MAT / Q-MAT+ error-aware medial mesh extraction/simplification | Pending upstream feasibility and execution |
| E06 | MATFP feature-preserving extraction | Pending upstream feasibility and execution |

For each run save raw geometry/connectivity, centre radii, source correspondences if available, intermediate states, timing/memory, logs, input/output hashes, transforms and tool revisions. E02 specifically tests whether thickness disappears before in-plane dimensions are lost; current cMCF fails this on scapula, pelvis and bent plate. E03 retains broad candidate distributions but has high complexity and sampling-dependent spurious topology. Test official methods before selecting a winner. A blocked upstream method must have an explicit documented disposition; a proxy is not equivalent.

Follow-up controls: equal-density and equal-site-budget sampling (current remesh comparison confounds density/distribution), topology and loop localization, sphere/cone/slab reconstruction, bidirectional sampled surface distances, local thickness and volumetric IoU. Compare raw extraction separately from any method-internal simplification. Establish meaningful baseline thresholds, not merely process completion. Gate: a reproducible comparison identifying which representations preserve the important structure, which fail, and remaining blockers/tradeoffs. No need to wait for all later robustness experiments to evaluate initial feasibility, but do not call the official experiment matrix complete prematurely.

## Phase 2 — Structural simplification and protrusion rejection (planned)

| ID | Experiment |
|---|---|
| E07 | Branch length |
| E08 | Relative medial radius |
| E09 | Original surface coverage |
| E10 | Scale Axis Transform (SAT) |
| E11 | Persistence across abstraction levels |
| E12 | Reconstruction error after feature removal |
| E13 | Combined significance score |

Compare each strategy independently before combining them. Investigate Q-MAT/Q-MAT+ and structural MAT-style correspondence-aware simplification. A small-volume feature can be significant if it represents a coherent long ridge. Preserve raw outputs, record Pareto curves of complexity vs geometry and topology, and distinguish user abstraction level from meshing density. Use small and large artificial bumps and independently constructed meaningful feature-removal controls (e.g. removal of the scapular spine; not yet generated). Insignificant perturbations should not change the dominant primitive structure; significant changes should. Preserve the pelvis/ring tunnel. Gate: repeatable topology-aware reduction with robust rejection of small bumps and retention of significant thin structures; establish measured tolerances before declaring success.

## Phase 3 — Dimensional classification (planned)

| ID | Experiment |
|---|---|
| E14 | Medial complex connectivity-based classification |
| E15 | Local PCA of volumetric samples |
| E16 | Multiscale PCA |
| E17 | Local thickness-to-extent ratios |
| E18 | Shape Diameter Function segmentation |
| E19 | Combined classification with spatial regularization |

Identify coherent 0D compact, 1D sweep and 2D plate regions, with stable transitions. Local PCA must be evaluated at multiple scales: a curved tube may appear sheet-like at large scale, a plate compact at tiny scale. Avoid many tiny alternating regions. Compare region extent, continuity, medial connectivity, coverage and local thickness; investigate whether mid-surface extraction better describes plate bodies than raw MAT. Gate: meaningful segmentation on synthetic controls and all bones, especially scapular body and iliac wing, without semantic hardcoding.

## Phase 4 — Intrinsic axial parameterization (planned)

Recover intrinsic coordinates, not world XYZ. Curves: arclength parameter, stable spline fitting and rotation-minimizing frames, variable cross-section contour/width/height/twist. Sheets: compare harmonic parameterization, Laplace–Beltrami eigenfunctions, boundary-constrained parameterization; recover curved 2D domain, boundary loops, principal bending directions and local thickness. Compact regions: fit local principal axes or an appropriate volumetric parameterization. Allow coordinate ambiguities, multiple charts and loop seams rather than assuming a unique canonical axis. Investigate Reeb graphs if useful for loops and intrinsic paths. Gate: stable, reproducible coordinates that permit editable reconstruction and do not introduce artificial bridges or parameterization foldovers.

## Phase 5 — Primitive fitting (planned)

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
