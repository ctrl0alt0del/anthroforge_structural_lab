# AnthroForge Structural Lab — agent instructions

This is an experimental geometry-processing project, not the production AnthroForge application. Its goal is inverse procedural modeling: extract meaningful, editable mixed-dimensional structural primitives from arbitrary meshes, without knowing the object's anatomical identity.

## Read before making changes

1. `docs/handoff.md` — current state, first local session, blockers and immediate research tasks.
2. `docs/roadmap.md` — complete eight-phase plan, experiment IDs and success criteria.
3. `README.md` and `docs/research.md` — build commands, architecture and run contract.
4. `docs/phase0.md`, `docs/phase1.md`, `docs/mattopo.md` — measured results, caveats and external-tool setup.
5. `benchmarks/phase1-matrix.csv` — status of the planned extraction experiments. Do not confuse a proxy implementation with its upstream target.

## Research rules

- Protect the original data: `inventory/objects/` and `inventory/entries/` are content-addressed, immutable by the inventory API. Verify hashes before and after experiments. Never repair, normalize or overwrite original specimens. Preserve the accepted `benchmarks/phase0-v2/` and historical Phase 1 outputs; write new derived data to uniquely named `runs/` directories.
- Use one documented, anatomy-independent algorithm and configuration per comparison. Bone names are evaluation labels only. Do not hardcode landmarks, axis choices, shape classes or thresholds specific to a specimen. Do not tune on scapula alone and claim generality.
- Prioritize existing suitable open-source research implementations; record their versions, exact revisions, licenses, dependencies, and any patches. Keep third-party projects separate from the C++17 CPU core. GPL research tools are not automatically production dependencies.
- Treat points, free edges, and sheet faces as first-class medial complex elements. Do not force broad sheets into curves, and do not assume every sheet has a unique canonical axis. The target is robust structural abstraction, not merely minimizing vertex count.
- Before feature pruning, preserve raw extractor results and intermediate stages. Preserve correspondence, local radii, coordinate transforms and provenance whenever available. Report unavailable measurements explicitly.
- Distinguish execution success from geometric success, and measured observations from hypotheses. A visually convincing picture or matching Euler characteristic is not enough. Report homology, geometric embedding, reconstruction, local thickness and complexity separately. Correct abstract Betti numbers do not prove geometric loop localization.
- Do not treat cMCF + greedy graph contraction as official CGAL MCF, or the raw Qhull Voronoi approximation as a certified MAT, MATTopo, Q-MAT or MATFP. Never fabricate measurements or mark blocked experiments as complete.
- Use CPU execution for the portable core. On a local CUDA host, probe `nvidia-smi`, `nvcc --version`, compiler and toolchain first; do not assume CUDA or WSL is installed. Ask for approval before driver/system-level changes where required. Prefer WSL2 for the upstream Linux-oriented CUDA tools if available.
- Keep the visualization headless and reproducible. Produce images from actual extracted geometry, with clearly identified representation (centres, graph, sheets, or reconstructed surface), fixed shared coordinates and units. Never use illustrative geometry as evidence of algorithm output.
- Use the existing `tools/run_experiment.py`, `.ma` reader, homology evaluator, and benchmark manifests where appropriate. Extend them rather than invent a parallel framework. Add focused tests for new geometry operations and regressions.
- Update the experiment matrix, relevant phase report and `docs/handoff.md` at each meaningful milestone. Keep negative results and unresolved limitations. Report actual commands, failures, outputs and evidence paths. Do not advance to later phases as if unfinished earlier experiments passed.

## Current priority

Phase 0 and the Phase 1 extraction comparison are complete for the initial inventory. Read `docs/phase1-decision.md` and `experiments/phase1/README.md` before continuing. Current Phase 2 classifies the original surfaces using E17 and native CGAL patches (historical E14–E19). Current Phase 3 used those final region and patch arrays to run E07–E13 on all four routed bones in two guidance arms. Read `docs/structural-simplification.md` and `experiments/simplification/README.md` for outcomes and replay. E07–E13 are the unguided baseline and the combined rule failed its acceptance gate. Read `docs/phase2-results.md` and `experiments/phase2/README.md` before extending the comparison. Preserve the primary scapula thinning failure and its successful sensitivity run as separate results.
