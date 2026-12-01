# Phase 0 — benchmark preparation

Status: **complete for the initial eight-specimen benchmark.** All four pinned anatomical STLs were supplied and matched the source Git blob IDs. The final `benchmarks/phase0-v2/acceptance.json` reports 96/96 accepted variants and no failures. No extractor has been run yet.

## 1. Pinned anatomical selection

BodyParts3D mirror `Kevin-Mattheus-Moerman/BodyParts3D`: right fifth rib (FMA8066), right femur (FMA24474), right scapula (FMA13395), right hip bone (FMA16586). A single os coxae, not the full pelvis. These are untouched *mirror* binary STL bytes (the mirror converted BodyParts3D OBJ data). `inventory/bodyparts3d_sources.json` pins the Git blob SHA-1 of each. SHA-256, byte counts and triangle counts are recorded for all four. The importer validates the Git blob hash for every asset, checks binary STL record length, then registers bytes by SHA-256. The original bytes are now bundled in the content-addressed inventory. Source units are mm, with the atlas's original coordinates retained. See `inventory/ATTRIBUTION.md` for the current publisher license and derivative attribution.

## 2. Reproduce on a network-enabled machine (Windows, Linux/WSL)

```sh
python -m pip install -r requirements-phase0.txt
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
python tools/inventory.py verify --require-all
python tools/phase0.py --out runs/phase0-reproduction --require-all --samples 1024
python tools/phase0_acceptance.py --dataset runs/phase0-reproduction --out runs/phase0-reproduction/acceptance.json
```

Alternatively obtain the exact four files in one directory (`FMA8066.stl`, `FMA24474.stl`, `FMA13395.stl`, `FMA16586.stl`) and pass `--from-dir /path/to/meshes` to the importer. The raw source URL is validated against the pin; if changed or unavailable, the GitHub blob API is tried by immutable SHA. GitHub API rate limits may affect the fallback. Use a new specimen ID and new dataset run for any different source; do not edit pinned records.

Run `python tools/phase0.py --synthetic-only --out runs/phase0-synthetic-v2` to run without anatomy. The bundled run uses 1024 samples per direction; the default is 2048. `--anatomy-only --require-all` skips synthetic generation. Output directories must not exist. Run IDs are never overwritten by the tools. Keep the immutable inventory separate from generated benchmark and extraction results.

## 3. Produced variants (12 per mesh)

| Variant | Procedure | Expected topology |
|---|---|---|
| baseline | Exact-coordinate weld and bbox-diagonal normalization | Same |
| isotropic_remesh | Approximate isotropic split/collapse/flip/tangential relaxation with surface projection and stage rejection | Same |
| decimated | VTK DecimatePro, initial target 65% reduction, lower reduction on invalid output | Same |
| subdivided | One midpoint subdivision | Same |
| rotated | Euler XYZ [31,67,19] degrees | Same |
| rescaled | 3.7x | Same |
| noise_low / noise_high | Seeded normal noise, 4% / 12% of local edge length (capped) | Same |
| bump_small / bump_large | Smooth local geodesic bump, height 10% / 40% of patch radius | Same |
| smoothed | Taubin smoothing (10 iterations) | Same |
| damaged_open | Remove first face to create an intentional opening | Changed |

The normalization transform maps source bounding-box center to the origin and source bounding-box diagonal to one. Inverse coordinate transforms are recorded; smoothing/noise/remeshing themselves are not invertible. The isotropic remesher aims for an area-derived uniform edge length, targets 2,500–16,000 faces (not a hard face cap), optionally predecimates very dense meshes, splits edges longer than 4/3 target, collapses edges shorter than 0.8 target subject to local link and normal tests, flips edges for valence/length improvement, and applies tangential relaxation projected onto the reference. Each stage is checked and rejected if topology or embedding fails. The output need not be perfectly isotropic; stage history is recorded. The scapula rejected several collapse/flip stages. No automatic source repair or filling is applied. Invalid surfaces must be reviewed; an explicitly derived repair can be added after assessing each mesh. Perturbations are independent, not chained; seed 20261201 is default. Bumps are geodesic to avoid accidentally perturbing the opposite face of a thin plate, but large normal displacement may still create self-intersections. One sampled bump location is only a first noise-rejection test, not an exhaustive challenge suite.

## 4. Synthetic controls

The four fixture meshes and their `.ma` generating structures are separate from anatomy:
- curved tube: analytic curve (indicative radii), genus zero;
- bent plate: analytic surface, genus zero;
- branch: discretized union of capsules around a Y-shaped graph, genus zero;
- ring: torus and its center circle, genus one.

The generating structures are not exact MATs for the bent plate or branching capsule union. They are intended to evaluate recovered macro-structure, not MAT equivalence. The `.ma` files are in `synthetic_source/` in their source coordinate frames; apply each `source.json` normalization and scale radii by the same factor before overlaying on normalized baseline meshes.

## 5. Evaluation and run contract

`manifest.json` includes versions, source IDs and hashes, per-variant parameters, seed, original-to-variant coordinate transforms and inverse, metrics, hashes, validation flags, failures and known limitations. `summary.csv` provides a comparable tabular view. `overview.png` renders a synchronized isometric montage. The individual JSONs next to each variant provide the same provenance.

Metrics: counts, edge-length distribution and coefficient of variation, connected components, boundary/nonmanifold edges, nonmanifold vertex links, duplicate/degenerate faces, winding, signed volume where valid, surface area, bounding boxes and Euler characteristic. Surface Betti numbers are computed only for closed orientable manifold surfaces (not solid Betti numbers). Embeddedness is checked using the C++ BVH/SAT diagnostic, including coplanar cases. Incident triangles are trimmed inward by 1e-6 of their centroid displacement to distinguish adjacency from overlap; near-boundary or degenerate intersections can be missed. This is a practical floating-point diagnostic, not a mathematically certified predicate. Local thickness is estimated in the acceptance audit using 4,096 area-weighted inward normal rays. It is a proxy, not true local feature size. Volume IoU and spatially resolved thickness error remain Phase 1+ metrics. Sampled bidirectional surface-to-triangle distances use VTK cell locators; mean, RMS, p95 and sampled maximum are estimates, not certified Hausdorff bounds. Distances for benchmark variants are measured after undoing rigid/scale perturbations, in normalized reference coordinates.

A valid unchanged mesh has zero error up to numeric precision, but a topology-preserving change may still have unacceptable geometry. The acceptance audit checks exact-equivalence variants against a 1e-9 normalized sampled maximum distance, remesh p95 <= 0.005 normalized diagonal, improved edge CV for initially nonuniform meshes, low-resolution decimation p95 <= 0.025 diagonal, and actual nonzero vertex displacement for perturbations. Provisional Phase 1 reconstruction targets: fine p95 <= min(0.005 * diagonal, 0.25 * inward thickness p10); medium p95 <= min(0.01 * diagonal, 0.5 * thickness p10). These are engineering starting points, not validated algorithm thresholds. The damaged variant should have boundary edges and is meant to exercise rejection/repair. The test report passing means only that the defined checks passed, not that the mesh is suitable for every extractor.

Run external algorithms using `tools/run_experiment.py`. Example smoke test (copies geometry; not an extractor):

```sh
python tools/run_experiment.py --dataset benchmarks/phase0-v2 --specimen ring --variant baseline --algorithm io-smoke --version 1 --out runs/smoke-001 --reconstruction reconstructed.obj -- python -c 'import shutil; shutil.copyfile(r"{input}",r"{out}/reconstructed.obj")'
```

For real extractors, use absolute executable paths (the subprocess working directory is the run directory), `{input}` and `{out}` placeholders, `--parameters` JSON and explicit algorithm version/commit. `--medial result.ma --aflab /absolute/path/to/aflab --render` invokes the C++ inspector and renderer. `--reconstruction mesh.obj` adds reconstruction stats and sampled distances in the input coordinate frame. The runner copies and verifies input, captures stdout/stderr, elapsed time, exit status, output hashes and geometry metrics. Peak memory, CUDA/GPU and compiler metadata are not yet automatically measured; supply via `--parameters` as needed. The harness is not a security sandbox; run only trusted local commands. It does not inject seeds into unknown backends: pass the seed explicitly in their command/config.

## 6. Phase 0 completion gates — passed

1. Four pinned assets imported, source and content checksums verified.
2. All four source meshes are connected, closed, consistently wound, positive-volume, with no detected self-intersections or nonmanifold vertices/edges; no source repairs required. Pelvis surface Betti [1,2,1], remaining anatomical surfaces [1,0,1].
3. Final dataset: 96/96 expected topology and embedding outcomes, eight intentionally open meshes. Audit verifies mesh hashes and geometry gates. In the first run, aggressive synthetic branch and ring decimation produced seven and four detected intersections, respectively. The accepted run backs off to 55% reduction in those two cases. Remeshing uses independently validated stages and no failed stage is retained.
4. Four CTest suites and 11 Python tests passed. New tests cover crossing and coplanar triangles, valid adjacent triangles, shared-vertex intersections, clean closed meshes, and remeshing a ring. Runner smoke test passes; intentional damaged input is rejected unless explicitly enabled.
5. Ready for Phase 1 CPU extraction baselines; MATTopo still needs a CUDA-equipped host and tetrahedral preprocessing. Do not interpret Phase 0 results as skeletonization accuracy.

The initial inventory comprises one atlas, not diverse anatomical subjects; perturbation variants are seeded and use one bump location per specimen. Add more independent specimens, more feature locations and exact-predicate verification if needed before production decisions. See `acceptance.json` for the numerical audit, `summary.csv` for all variants, and `manifest.json` for full provenance and rejected-operation histories.
