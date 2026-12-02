# Research protocol

Initial inventory: individual rib, femur, scapula and pelvis. For pelvis, confirm whether the asset is a single hip bone or a full pelvic assembly; document topology rather than assume it. Use the same candidate extractors and configurations on each specimen. Anatomical names are evaluation labels, not extractor inputs.

1. Validate original mesh: connected components, holes, nonmanifold edges, winding, scale and units. Keep every repair/normalization as a derived asset with an invertible transform where applicable.
2. Compare raw extraction: CGAL MCF curve and intermediate meso-skeletons, raw MAT, MATTopo. Retain original output and medial correspondence data if available. Test CPU and GPU backends independently; no production dependency selected yet.
3. Classify the original geometry into compact, sweep and plate regions. Preserve the source-face IDs, E17 dimensions, connected regions, and native CGAL patch boundaries.
4. Compare structural simplification within this context. Quantify coverage, branch support, removal impact and local thickness. Protect significant connections and openings. Compare Phase 4 coordinates and test edits on matched original and simplified inputs.
5. Fit intrinsic coordinates and editable primitives to the retained regions and their interfaces.
6. Measure reconstruction separately for the medial complex and fitted SCPs: symmetric sampled distance, p95 and Hausdorff estimates, local thickness, volumetric IoU, topology (Betti numbers, not Euler characteristic alone), parameter count and runtime. Evaluate variants of triangulation, rotation, scale and noise. Provisional surface-error thresholds are now calibrated against baseline diagonal and inward-ray thickness in `benchmarks/phase0-v2/acceptance.json`; structural thresholds must be established after extraction baselines.

## Run contract

Each derived run lives in `runs/<unique-run-id>/` and stores a JSON manifest with the verified input ID/SHA-256, mesh variant and provenance, extractor and commit, parameters/seed, compiler/OS/GPU, coordinate transform (original to working frame and inverse), input/output file hashes, command, logs, runtime/memory, metrics, and image reports. Never reuse run IDs to overwrite results. `run.template.json` provides a starter layout.

The first synthetic controls demonstrate renderer and mixed-dimensional parser behavior only. Add analytic branch, perforated plate/ring, and thin-feature/noise fixtures before evaluating simplification quality. Phase 0 now adds branch and ring controls, deterministic perturbations and measured synthetic benchmark results. All four original anatomical STLs have been imported, verified and validated. The accepted Phase 0 run is `benchmarks/phase0-v2`, with 96 variants and zero final acceptance failures. See phase0.md.
