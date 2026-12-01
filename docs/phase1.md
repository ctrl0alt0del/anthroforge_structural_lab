# Phase 1 — structural extraction

The initial eight-specimen research comparison is complete. The [Phase 1 decision](phase1-decision.md) records the upstream results, failures, reconstruction measurements and qualification for Phase 2. The [reproduction guide](../experiments/phase1/README.md) identifies the exact inputs, patches and evidence archives.

## Historical CPU results at v0.4

The original four BodyParts3D meshes remain immutable. Input variants and coordinate transforms come from the accepted Phase 0 dataset. No anatomy-specific extraction parameters or significance pruning were used.

## Experiment contract

All eight baseline specimens (rib, femur, scapula, hip bone, curved tube, bent plate, branch, ring) were processed by both methods (16 runs). The four anatomical specimens and bent plate were also processed using the Phase 0 isotropic remesh variant (10 runs). All 26 processes completed with parseable outputs, verified input/output hashes, and no changes to the immutable inventory. Process success is NOT structural acceptance. The existing runner saves copied input, parameters, transform, logs, output checksums, and execution time. Extractor metrics include elapsed seconds and Python process peak RSS (not whole-process-tree memory). Each run directory is write-once by convention. Linux/WSL execution tested; Windows native batch script paths not yet tested.

### Contraction (E01/E02 proxy)

Conformalized MCF based on Kazhdan, Solomon and Ben-Chen (2012), *Can Mean-Curvature Flow Be Modified to Be Non-singular?* https://mirelabc.github.io/publications/cmcf.pdf. Fixed initial cotangent stiffness S and current lumped mass M, implicit solve `(M + dt*S) x_next = M*x`. Same normalized log-spaced time step sequence (22 steps, 1e-7 to 0.012 times squared bounding-box diagonal); every contracted vertex retains its original index. Stop if area ratio <0.005 or extent ratio <0.12. The graph stage is the first with area ratio <=0.08 (or final available stage). C++ `aflab_contract_graph` greedily contracts shortest triangle-incident edges, merges repeated simplices, and retains remaining free edges. It does not implement CGAL's medially centered forces, degeneracy protection, remeshing, or topology guarantees. Graph `.ma` radii use negative signed distance to the input triangle surface clamped to zero. Each original vertex maps to a graph node. Contraction stage meshes can have self-intersections or leave the solid; these are measured failures, not acceptable SCPs.

Intermediate analysis samples 4,096 area-weighted surface points, traces inward first hits on opposite-facing triangles (normal dot <= -0.7), and tracks barycentric correspondences through each stage. Thinnest quartile of valid ray chords is evaluated. Candidate screen: at least 80% original bbox diagonal, median thin chord ratio <=20%, <=5% thin-pair midpoints outside input. These arbitrary initial engineering gates are not validated anatomical requirements. Rib, femur and synthetic curved tube pass the screen; scapula, pelvis, bent plate, branch and ring do not. Scapula/pelvis have no nonzero stage with both >=80% extent and reduced thin-pair median separation; the overview's best stage is therefore step 0. The stage selected for graph extraction is separate from the candidate-screen stage. Its bbox extent is 82.8% rib, 74.9% femur, 14.9% scapula, 27.3% pelvis. The scapula graph has one outside vertex; the bent plate graph has three. All curve graphs happen to have the correct abstract Betti numbers on this small dataset; that does not imply geometric accuracy.

Official CGAL MCF API: https://doc.cgal.org/latest/Surface_mesh_skeletonization/index.html. CGAL headers absent, dependency downloads blocked by DNS; no official result generated. Do not equate the cMCF baseline with CGAL's method.

### Raw interior Voronoi (E03 approximate)

SciPy/Qhull Voronoi from input surface vertices, retaining finite vertices within the solid according to VTK signed distance. Finite ridge polygons are angularly ordered and triangulated. Interior edge midpoint and face centroid/edge-midpoint screens remove some exterior connectivity; unbounded ridges are omitted. A radius is the distance to the actual triangle surface rather than the sampled sites. The farthest interior Voronoi vertex in each site region is retained as an interior-pole candidate and mapped to the source surface vertex. The complete raw complex and separate pole point set are saved; no significance pruning or sheet fitting. See Amenta, Choi, Kolluri (2001), *The power crust, unions of balls, and the medial axis transform*, DOI 10.1016/S0925-7721(01)00017-7. This implementation is **not** power crust, a certified MAT, MATTopo, Q-MAT, or MATFP. In three dimensions finite sampling introduces sliver artifacts. VTK sign and finite-point edge/face containment tests are approximate, not proof of containment. The nearest-32-centres ball gap at 2,048 sampled surface points is only a coverage diagnostic, NOT bidirectional reconstruction error or IoU. Pole candidates are not guaranteed maximal balls and their graph has not been reconstructed. No certified surface reconstruction or primitive fitting yet.

### Exact combinatorial topology diagnostic

`aflab_homology FILE.ma` computes Betti numbers over GF(2) for the abstract point-edge-triangle complex. It deduplicates simplices, includes implicit triangle edges, computes b0 by union-find, rank of boundary_2 by free-edge elimination and residual sparse GF(2) column reduction. `b1=E-V+b0-rank`, `b2=F-rank`. This is exact for the supplied combinatorial complex, not for its geometric embedding or union of spheres. Expected solid Betti [1,0,0] except pelvis/ring [1,1,0]. This differs from the closed surface Betti values recorded in Phase 0.

| Voronoi input | Original Betti | Isotropic-remesh Betti |
|---|---|---|
| Rib | [1,0,0] | [1,6,0] |
| Femur | [1,0,0] | [1,6,0] |
| Scapula | [5,72,0] | [1,7,0] |
| Pelvis | [7,10,0] | [1,1,0] |
| Bent plate | [16,0,0] | [1,0,0] |

Remeshing improves connectivity and reduces spurious cycles for scapula, pelvis and bent plate but introduces false cycles for rib/femur. It is not universally beneficial for topology. The comparison changes both density and distribution of input sites; effects cannot be attributed solely to uniformity. Test equal site budgets in a follow-up. The remeshed pelvis is the most encouraging raw mixed-dimensional result so far, but matching abstract homology cannot establish that the loop geometrically matches the obturator foramen without checking location/embedding. The `sheets.png` broadside render shows the opening visually. Raw Voronoi candidate count remains excessive. No anatomy-specific assumptions were made in either extraction method.

## Deliverables / reproduction

- `benchmarks/phase1-cpu-baseline` and `benchmarks/phase1-cpu-remesh`: 26 run folders including inputs, `.ma`, correspondences, logs, stage arrays for cMCF, and manifests.
- `benchmarks/phase1-cpu-analysis`: combined results CSV/JSON, `homology.json`, `opposing_chords.json`, overview/contraction/sheet PNGs, audit and test logs.
- `benchmarks/phase1-matrix.csv`: official planned experiment status (E01–E06); do not mark upstream tests complete.
- `src/contract_graph.cpp`, `src/homology.cpp`, `tools/phase1_extract.py`, `tools/phase1_batch.py`, `tools/phase1_analyze.py`, `tools/phase1_sheet_view.py`, `tests/test_phase1.py`.

See README for commands. 7 new Phase 1 Python tests pass (stiffness symmetry/PSD, graph/disk/sphere Betti, ring graph and remeshed plate contracts); 4 original CTest suites pass. All 26 run-manifest output hashes verified. All four original inventory hashes verified. The full Phase 0 suite was not rerun because its code/data were unchanged.

## Next research actions

1. Official CGAL MCF and intermediate meso-skeleton baseline on the same eight inputs once CGAL/Eigen dependencies can be installed. Preserve official outputs separately; do not tune on specific bone names.
2. E04 MATTopo on CUDA host: tetrahedralize the identical benchmark surfaces, verify mesh provenance and evaluate full complex plus correspondence, Betti and reconstruction. No CUDA or nvcc exposed in this cloud. Existing `docs/mattopo.md` covers setup.
3. Evaluate Q-MAT/Q-MAT+ and MATFP as planned, with separate version/license records. Compare their raw/processed structures and the quality/complexity tradeoff. This is where error-aware simplification can be assessed before designing Phase 2.
4. Compare equal-budget sampling, full sphere/slab reconstruction (symmetric sampled distances, IoU), loop localization and actual local medial thickness. Then evaluate perturbation variants and derive pruning rules. Do not begin production SCP extraction based solely on these two initial baselines.
