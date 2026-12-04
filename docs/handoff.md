# Structural Lab research handoff

Phase 5 ran twice on the four routed bones. Of six dimensional regions, two have a qualifying fit. An eight-station elliptical rib sweep has 64 fitted parameters and 4.64% maximum sampled surface error. The femoral head selected the nine-parameter ellipsoid at 2.88%. A 16-station shaft sweep removed the observed crossings but reached 5.46% error. Its measured attachment to the independent head fit has 3.94% maximum separation. The closest scapula fit had the wrong skin topology, and the closest hip fit retained 71.49% of the measured projected opening. The hip curve still lacks a guide. The editor presents passing and rejected fits, editable controls, restored surfaces and the source overlay. [Results](phase5-results.html) · [Full matrix](../benchmarks/phase5/matrix.csv) · [Live editor](http://127.0.0.1:63372/?phase=fit&specimen=scapula)

The current 5% sheet retest reproduced on both runs. Scapula cleared the opposite-wall area gate (85.08%), hip reached 77.21%, and both recovered middle surfaces crossed. Direct uniform UV passed on every simplified medial chart. The isolated native bend moved without intersections in both directions on 14 of 15 movable hip charts and 21 of 22 scapula charts. Coupled or thickened solid edits remain open. [Illustrated retest](phase4-transfer.html#sheet-retest) · [Phase 4 results](phase4-results.md#current-editor-sheet-at-5-tolerance)

Phase 3 now has one feature and sheet panel with fixed dimensional and patch guidance. At 5% the guided hip has 143 faces and the scapula has 194. Applying the saved acromion cut produces a 174-face sheet. The restored surface, export and Phase 4 sheet input use the same resolution and applied edit. [Editor workflow](../experiments/editor/README.md)

The four marked hip bumps now have a mixed rim–junction relaxation comparison. With the separate 3% travel limit, the right step fell from 2.65% to 0.49% of the hip diagonal and the top carrier path from 2.19% to 0.20%. Removing the nine-face top flap left 464 faces. The left zigzag still measures 1.87%. [Inspect the trials](seam-relax.html) · [Methods and results](../experiments/sheet_simplification/DETAIL-CLEANUP.md#stronger-relaxation-at-the-four-marked-hip-bumps)

The detail study opens with unrestricted footprint change, 8% island diameter and 1.5% curve deviation. The current treatment fits a whole inward notch or outward bulge between its shoulders. A fresh scan detected four excursions on the scapula (previously 11) and five on the hip (previously 10). The meshes have 468 and 473 faces. Select any measured stretch to inspect its profile and compare it with the earlier rounding experiment. [Interactive experiment](detail-cleanup.html) · [Methods, measurements and replay](../experiments/sheet_simplification/DETAIL-CLEANUP.md)

The earlier footprint-limited preset produced 524 scapula faces and 531 hip faces with one connected rim-and-junction network each. Their whole networks use 201 and 176 control points. That preset limits footprint change to 2% in three views of the 5% input.

The Phase 3.1 curve experiment rebuilt the scapula with 853 faces and the hip with 1,064 at the 2% cleanup setting. Four and two small rim/junction groups remain. Both preserved source homology and had zero detected crossings, while the first edge-on view lost about 10% of the original footprint. The viewer can isolate individual original groups and compare the same paths before and after fairing. [Interactive comparison](rim-network.html) · [Method and replay](../experiments/sheet_simplification/RIM-NETWORK.md)

Phase 3.1 also tested enclosing boundaries. At 2%, quadric 3D contraction removed 67.7% of scapula faces and 50.9% of hip faces with full broad-view coverage and zero detected crossings. The rim and junction arcs changed. Read the [edge-on views and full benchmark](sheet-enclosure.html) and [methods and replay](../experiments/sheet_simplification/ENCLOSURE.md).

Phase 3.1 compares four published approaches to simplifying an extracted sheet and a supplemental combination on the routed scapula and hip. The measurements include rim drift, junction correspondence, medial radius, crossings and face count at three tolerances. [Interactive results](phase3-1.html) · [Implementation provenance and replay](../experiments/sheet_simplification/README.md)

The [unified editor](http://127.0.0.1:63372/) carries one of the four bones through Phases 1–4. The selected reduced model, or the actual surface produced by a guarded edit, can be passed into live coordinate checks. The atlas deep-links to the matching phase and specimen. See the [controls, tested outcomes and launch command](../experiments/editor/README.md#unified-structural-lab-editor).

Current order: **extraction → dimensional classification (Phase 2) → structural simplification and feature rejection (Phase 3) → intrinsic coordinates (Phase 4)**. Keep the connected dimensions, native candidate boundaries and source correspondence available when examining a feature. Compare original and simplified inputs with the same Phase 4 measurements. [Current roadmap](roadmap.md) · [Scapula boundary experiment](phase4-results.md#can-patch-boundaries-help-simplification)

Current Phase 2 ran twice with CGAL for rib/femur and MATTopo for hip bone/scapula. Six connected regions across the four bones reached the editor. The femur changed to one 1D and one 0D region, including the exploratory head cap. The historical ten-specimen Phase 4 archive used the earlier labels. [Four-bone results](phase3-results.md#current-four-bone-result) · [Phase 2 matrix](../benchmarks/dimensional-classification/metrics.csv)

Phase 2 is settled on the patch vote and native candidate boundaries. Current Phase 3 ran all seven methods twice on each of the four bones with and without the additional patch constraints. Patches 5 and 10 isolated most of the editor’s acromion reference. General-purpose contraction and scale filtering did not reproduce a selective removal. The historical Phase 4 coordinate archive keeps its original inputs. [Current result](structural-simplification.md) · [Interactive atlas](structural-simplification.html) · [Reproduction](../experiments/simplification/README.md)

The paired Phase 4 check of all 224 Phase 3 outputs is complete. E07, E08, E11 and E13 gave the rib an ordinary crossing-free loft at the comparison settings. The compact femoral head passes with the final Phase 2 mask even before simplification. The shaft, hip bone and scapula still fail. The source-skin acromion split left thousands of middle-sheet crossings on the blade. Use the [current comparison](phase4-transfer.html), [measurements and conclusions](phase4-results.md#does-the-final-phase-3-improve-phase-4) and [reproduction commands](../experiments/phase4_transfer/README.md) alongside the original coordinate atlas.

## Experiment history under the original numbering

Phase 4 ran twice on the settled E17-by-CGAL-patch regions. A single rib path supported 34 measured sections and a local width edit with zero detected intersections. The same policy lost a substantial arm on the branching control. The bent-plate chart passed a bend and thickness edit. The whole scapula failed coverage and physical embedding despite zero UV folds for uniform weights. Use the [Phase 4 atlas](phase4-results.html), [findings](phase4-results.md) and [replay protocol](../experiments/phase4/README.md). Preserve Phase 3 region IDs and existing extraction inputs for comparison.

The Phase 3 atlas displays 0D point, 1D curve and 2D sheet predictions on individual connected regions. Select a region or click the same surface point across methods. Region IDs and dimensions are exported in the [region table](../benchmarks/phase3/regions.csv). The [guide illustration](../benchmarks/phase3/primitive-guides.png) shows the known synthetic generators.

Phase 3 E14–E19 are measured on eight archived baselines and two analytic controls. The original input surfaces and medial structures were used because the Phase 2 simplifier failed qualification. E17 passed six original screens, E19 three. E19 captured the main scapular and iliac plates, exceeded the fragmentation limit on both, and misclassified the torus and branching tube. Keep Phase 4 unqualified. [Illustrated comparison](phase3-results.html) · [Results and limits](phase3-results.md) · [Reproduction and evidence](../experiments/phase3/README.md)

Phase 1 closed on 1 December 2026. MATTopo is the candidate for Phase 2 simplification on the initial eight specimens. Seven primary runs produced qualifying thinned meshes. The scapula required a second boundary-preserving tetrahedralization to complete thinning. Keep its primary failure, raw result and successful alternative in the comparison. Read the [decision and measurements](phase1-decision.md), [48-row experiment matrix](../benchmarks/phase1-matrix.csv) and [reproduction guide](../experiments/phase1/README.md).

The [scapula clipping repair](phase1-decision.md#repair-and-verification-on-the-original-scapula) fixes a rounded tetrahedron face-plane offset in libmat. On the original 407,385 tetrahedra the corrected GPU extractor thinned to 2,378 vertices with Betti numbers (1, 0, 0). A separately recovered copy of the original raw archive also thinned successfully. The updated checkout applies the repair by default. [Rerun evidence](../benchmarks/mattopo-power-clip/results.json)

The [interactive atlas](phase1-report.html) includes matched views of the input, medial mesh and reconstructed solid, plus the stage-by-stage CGAL screen and filterable records. Open the HTML in a browser.

A follow-up tested editable CGAL-guided lofts on all eight unchanged inputs at four profile budgets. The rib reached 91.7% volume overlap. The scapula reached 66.2% and retained self-intersections. Rebuilds, profile archives, topology checks and the single-ring rib edit are in the [loft experiment](cgal-guided-loft.md).

Phase 2 E07–E13 were executed across 57 input complexes. All half-budget E13 outputs reproduced. The score retained the controlled ridge and both measured openings, but seven informative bumps persisted and only the ring passed every baseline criterion. Half-budget sheet intersections were detected on all eight baselines. The tested rule remains unqualified for automatic preprocessing. [Results and limitations](phase2-results.md) · [Illustrated report with matched views and local cuts](phase2-results.html) · [Reproduction commands](../experiments/phase2/README.md) · [Experiment matrix](../benchmarks/phase2-matrix.csv)

The [seven-method comparison](phase2-results.md#method-comparison) pairs feature rejection with whole-shape fidelity on a common grid. E09 led on all four anatomical specimens at half budget. E10 rejected six of seven small bumps and eroded both ridge ends below the retention threshold. Its fixed scapula ball set scored 67.70% on the shared 216 grid and 77.31% on its native 144 grid. [Per-specimen overlap](../benchmarks/phase2/method-overlap-216.csv) · [Paired feature maps](../benchmarks/phase2/seven-method-features.png)

The [guided simplification pilot](guided-pilot.md) tested eight centred clicks and one ridge stroke against the guarded unmarked control. None of seven informative bumps met both feature and local material-preservation limits. The ridge stroke protected 23 centres and 121 incident triangles. All 27 endpoint sheets reproduced with zero detected crossings. Blind operator effort is pending. [Local trial](http://127.0.0.1:63371/guided-input/) · [Reproduction](../experiments/guided/README.md)

Anatomical review rejected the terminal-branch deletion as scattered scapula patches. Phase 2 remains failed. The [one-click acromion trial](http://127.0.0.1:63372/?example=acromion) instead selects a connected region on the original surface. Four acromion clicks agreed and measured neighboring structures were spared. The exact root and broader applicability remain unverified. [Implementation and reproduction](../experiments/editor/README.md) · [Probe measurements](../experiments/editor/acromion-results.json)

The [adjustable picker](http://127.0.0.1:63372/?example=ridge) adds a geodesic boundary offset and a separate scale for low surface details. A formerly excluded scapula root point now selects the wider patch. The plate ridge has a validated source-surface edit, while the femur bump was selectable but failed cap validation. Replay `experiments/editor/check_extent.py` with the paired shoulder inputs. [Measurements](../experiments/editor/extent-results.json)

The project-local WSL distribution for reruns is `AFStructuralLab`, with upstream checkouts and builds in `/opt/aflab`. Use the tracked archives to recover geometry on a fresh checkout.

---

## Historical handoff at v0.4.1

The following notes describe the imported handoff before the local Phase 1 experiments.

### State at import

The cloud research session built a portable C++17/CMake lab with Python/SciPy/VTK utilities. All original atlas meshes are already present; do not download substitutes. Phase 0 is accepted for the initial inventory (96 variants). Phase 1 is **in progress**: 26 executed CPU runs across two independent baselines, no official CGAL or MATTopo results. Q-MAT/Q-MAT+ and MATFP remain untested. This update adds documentation only; existing measurements and code are unchanged.

Read `AGENTS.md`, `docs/roadmap.md`, `README.md`, `docs/phase0.md`, `docs/phase1.md` and `docs/mattopo.md`. The full original roadmap, objectives and E01–E19 identifiers are preserved in `roadmap.md`. Continue the same research rather than starting a new project.

### Evidence locations

| Path | Purpose |
|---|---|
| `inventory/objects`, `inventory/entries`, `inventory/bodyparts3d_sources.json` | Immutable source files, metadata, pinned hashes |
| `benchmarks/phase0-v2/manifest.json`, `summary.csv`, `acceptance.json` | Accepted benchmark inputs and acceptance results |
| `benchmarks/phase0-v2/overview.png`, `anatomical-inventory.png` | Actual visual inventory |
| `benchmarks/phase1-cpu-baseline/`, `benchmarks/phase1-cpu-remesh/` | Raw run directories, outputs, manifests, logs, correspondences and contraction stages |
| `benchmarks/phase1-cpu-analysis/results.csv`, `homology.json`, `opposing_chords.json`, `audit.json` | Combined metrics and audit |
| `benchmarks/phase1-cpu-analysis/overview.png`, `sheets.png`, `contraction_curves.png` | Actual extraction visuals |
| `benchmarks/phase1-matrix.csv` | Planned upstream experiments and statuses |

### What we learned

- Unconstrained cMCF contraction is a poor universal baseline: final graph stage retains 82.8% original diagonal (rib), 74.9% (femur), 14.9% (scapula), 27.3% (pelvis). Correct graph topology does not mean correct geometry. No suitable intermediate stage found on scapula, pelvis or synthetic bent plate under provisional opposing-chord/extent screen. This does not disprove official CGAL MCF.
- Raw interior Voronoi approximations preserve broader mixed-dimensional geometry but generate many candidates, particularly scapula (182,036 on original mesh). The isotropic remeshed pelvis has abstract Betti [1,1,0]; the remeshed scapula still has 7 false cycles. Rib and femur acquire unwanted cycles after remeshing. Changes in site density and distribution are confounded. Neither method has completed full volumetric reconstruction validation.
- Favor testing a medial-complex intermediate representation rather than committing to global curve contraction. This is a research hypothesis, not a production architecture decision.

## Start the local session

Open the extracted project root in Codex. The intended local machine is Windows with an NVIDIA RTX 4080 (Ada, compute capability 8.9); WSL2/Linux is the proposed environment for upstream tools, not yet tested on this machine. Verify actual available GPU/toolchain and avoid assuming the desktop app itself can execute CUDA.

Run preflight from an appropriate Linux/WSL shell in the project root. Rebuild, do not reuse any cloud executables. An optional venv is recommended for Python dependencies:

```sh
nvidia-smi
nvcc --version
cmake --version
c++ --version
python3 --version
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-phase0.txt
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j2
ctest --test-dir build --output-on-failure
python tools/inventory.py verify --require-all
python tests/test_phase0.py
python tests/test_phase1.py
```

If `nvcc` or dependencies are absent, record the blocker and follow `docs/mattopo.md` and upstream compatibility instructions. Do not install a Linux display driver inside WSL; the Windows driver provides the GPU interface. The lab itself has no CUDA requirement. A full Phase 0 regeneration is not required for the handoff; verify the accepted files and use `README.md` reproduction commands if needed. Test local software before treating it as equivalent to the cloud environment.

## Next work packages (priority order)

1. **E04 MATTopo:** inspect upstream revision, license, actual CUDA/CMake dependencies and CLI, then build the external project in a separate ignored directory. Build fTetWild or an appropriate documented tetrahedralizer. Verify input mesh/tet provenance, geometry and coordinate frames. Start with a small synthetic control (bent plate or ring), verify `.ma` format/indexing, sphere radii, headless/GUI constraints, and the homology/renderer tools. Only then run the four anatomy meshes and other controls with a common configuration. Record sphere budget, thinning threshold, transform and tool versions. Preserve all raw results. The upstream example parameters in `mattopo.md` are starting values, not tuned results. Separate algorithm failures from dependency problems.
2. **E01/E02 official CGAL:** install compatible CGAL/Eigen, build a small standalone wrapper with correspondence and intermediate-state capture through the low-level API. Check what the official API actually exposes; do not promise intermediate data that it cannot provide. Run the same specimens with a shared config. Compare against the cMCF proxy and use the opposing-chord screen from Phase 1 as one diagnostic, not an absolute proof of a usable sheet.
3. **E05/E06:** investigate availability, license and dependencies for Q-MAT/Q-MAT+ and MATFP, execute when feasible, record raw/processed outputs separately. Document any inability to build or retrieve upstream code instead of silently substituting a different algorithm.
4. **Comparable evaluation:** equal-site-budget sampling controls; exact combinatorial homology plus geometric loop localization; reconstruction from medial spheres/cones/slabs with error and volumetric measurements; sensitivity to local thickness. Use the same input surface/coordinate frame for comparisons. Preserve measured runtime, complexity and memory with limitations. Do not call a nearest-centre ball-gap diagnostic a full reconstruction error.
5. **Phase 1 decision:** publish actual side-by-side renders, metrics, failures, versioned configs and the revised experiment matrix. Decide which methods advance to Phase 2 based on the measured structure/complexity/fidelity tradeoffs. Do not prune raw outputs or fit anatomical SCPs before this decision.

The first local session should prioritize MATTopo, since CUDA was the principal cloud blocker; CGAL can be investigated in parallel or if CUDA setup is blocked. Native Windows builds, upstream CUDA architecture adjustments, tetrahedralization quality and headless MATTopo integration remain untested. Exact setup choices depend on local toolchain and upstream revision.

## Suggested first prompt for Codex

> Read AGENTS.md, docs/handoff.md, docs/roadmap.md and the Phase 0/1 reports. Continue the existing AnthroForge Structural Lab research at Phase 1. First verify inventory, benchmark integrity, build/tests and local CUDA environment. Prioritize the official MATTopo E04 experiments using the RTX GPU and the existing benchmark inventory; use the upstream implementation where possible. Preserve raw data and save reproducible runs, real visualizations, metrics and negative results. Then continue the official CGAL and remaining Phase 1 comparison as feasible. Do not modify the immutable sources or mark approximations as official results. Update the experiment matrix, report and handoff with actual measured progress, limitations and next steps.

## Continuing across sessions

The code and reports are the source of truth, not chat memory. Save new work under `runs/<unique-id>` and update the phase report, matrix and handoff with commands, evidence paths, failures and status. Use version control locally, excluding toolchain builds and external checkouts; back up immutable data and experimental outputs separately. A future agent should resume from these durable artifacts. Do not assume any automatic sync with the cloud copy; transfer the updated project or selected results explicitly.
