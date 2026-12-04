# AnthroForge Structural Lab

Phase 5 fits editable primitives to all four routed bones. The eight-station rib sweep and femoral-head ellipsoid pass the regional screen. The femoral shaft and both whole-sheet fits remain experimental. [Open primitive fitting](http://127.0.0.1:63372/?phase=fit&specimen=rib) · [Illustrated comparison](docs/phase5-results.html) · [Protocol and replay](experiments/phase5/README.md)

The current MATTopo sheet simplifier produces low-poly sheets for the hip and scapula. The 5% Phase 4 retest measures wall pairing, direct UV coordinates and isolated bends on those sheets. [Interactive comparison](docs/current-sheet.html) · [Phase 4 retest at 5%](docs/phase4-transfer.html#sheet-retest) · [Algorithm and reproduction](experiments/sheet_simplification/CURRENT-SHEET.md)

[Open the Structural Lab editor](http://127.0.0.1:63372/) to work through extraction, dimensional classification, feature editing and coordinate checks on one specimen. It serves its own 3D assets, all seven simplification experiments and the earlier interactive tools. [Editor controls and local startup](experiments/editor/README.md#unified-structural-lab-editor)

The research order is **1. Extract → 2. Classify dimensions → 3. Simplify features → 4. Parameterize**. Phase 2 supplies both the connected 0D/1D/2D regions and the underlying CGAL patches. Phase 3 compares all seven simplification methods on four bones using dimensional regions alone and with patch boundaries. The original unguided experiments provide a historical baseline. [Research roadmap](docs/roadmap.md)

[Phase 2 classification atlas](docs/phase3-results.html) · [CGAL rib/femur and MATTopo pelvis/scapula results](docs/phase3-results.md#current-four-bone-result) · [Phase 3 simplification atlas](docs/structural-simplification.html) · [Acromion selection and seven-method results](docs/structural-simplification.md) · [Phase 4 coordinate atlas](docs/phase4-results.html) · [Does simplification improve Phase 4?](docs/phase4-transfer.html) · [Scapula boundary experiment](docs/phase4-results.md#can-patch-boundaries-help-simplification)

[Adjust the acromion boundary](http://127.0.0.1:63372/?example=acromion) · [Select the plate ridge](http://127.0.0.1:63372/?example=ridge) · [Prototype setup and controls](experiments/editor/README.md)

A portable C++17/CMake research sandbox for inverse procedural mesh modeling: mixed-dimensional medial complexes, multiscale simplification, axial parameterization and eventually editable SCPs. Phase 0 and the initial Phase 1 extraction comparison are complete. The [Phase 1 decision](docs/phase1-decision.md) compares six experiments across eight specimens and identifies MATTopo as a medial-sheet research candidate.

Open the [illustrated Phase 1 atlas](docs/phase1-report.html) in a browser to compare eight specimens, inspect all 70 CGAL contraction stages and filter the measured run records. The HTML file also works offline. Its [CGAL-guided loft experiment](docs/cgal-guided-loft.md) adds measured cross-sections, editable profile archives and a localized rib edit.

## Continue in Codex (v0.4.1 handoff)

Start at [AGENTS.md](AGENTS.md), [local research handoff](docs/handoff.md) and [full eight-phase roadmap](docs/roadmap.md). They preserve the research objective, algorithm comparison, E01–E19 experiment IDs, acceptance hypotheses, current limitations and next local steps. The [48-row experiment matrix](benchmarks/phase1-matrix.csv) records the completed Phase 1 comparison.

## Setup

CMake 3.20+, a C++17 compiler, and Python 3.10+ are sufficient for the CPU core and inventory. The optional headless renderer uses NumPy, matplotlib and trimesh. No CUDA dependency is required to build this repository.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
python -m pip install -r requirements.txt
```

On Linux/WSL, the executable is `build/aflab`; with Visual Studio's multi-config generator it is usually `build/Release/aflab.exe`. On Windows use `python` or `py -3` and adjust executable paths. Only Linux was tested in the initial cloud environment.

## 1. Register the original anatomical meshes

```sh
python tools/inventory.py add rib /path/to/rib.obj --units mm
python tools/inventory.py add femur /path/to/femur.obj --units mm
python tools/inventory.py add scapula /path/to/scapula.obj --units mm
python tools/inventory.py add pelvis /path/to/pelvis.obj --units mm
python tools/inventory.py verify --require-all
```

Use the actual units; omit `--units` if unknown. Record source/license/specimen details with `--provenance`. A different specimen or revised source requires a new immutable ID (`--id scapula-02`). Exact re-registration is idempotent. `resolve` verifies bytes and returns the absolute path. `list` and `verify` report pending kinds and corruption. Supported inventory formats include OBJ, STL, PLY, OFF, MSH, GLB, VTK and VTP; geometry parsing is a later step. Only self-contained geometry is registered (materials and external assets are not stored). Atomic publication uses hard links on the inventory filesystem, e.g. Linux ext4 or Windows NTFS. Do not use a filesystem lacking hard-link support.

```sh
python tools/inventory.py resolve scapula
```

The four anatomical sources are pinned in `inventory/bodyparts3d_sources.json`. All four exact anatomical STL files are bundled in the immutable inventory and verified against their pinned Git blob SHA-1 and SHA-256 hashes. For a fresh inventory, run `python tools/import_bodyparts3d.py` or use `--from-dir` with the exact four mirror STLs. See [Phase 0 protocol](docs/phase0.md) and [data attribution](inventory/ATTRIBUTION.md). Treat `inventory/` as immutable via its API: it copies input bytes, hashes SHA-256, refuses conflicting re-registration and verifies integrity. It is **not** an OS-level WORM store; a privileged filesystem user can alter records or bytes. Backup/commit or separately sign the records for stronger tamper evidence. Never write remeshing or extraction outputs back to the inventory.

## 2. Headless visualization and mixed-dimensional inspection

The core reads the MATTopo `.ma` format (0-based indices by default; use `--one-based` if needed), preserves edges not belonging to triangles, and reports isolated vertices, curve edges, sheet edges, connected components and Euler characteristic. It also generates two synthetic diagnostic fixtures with known center structures (not true computed MATs or anatomical models).

```sh
build/aflab demo runs/demo-001
build/aflab inspect-ma runs/demo-001/bent_plate.ma
python tools/render.py \
  --reference runs/demo-001/bent_plate.obj \
  --medial runs/demo-001/bent_plate.ma \
  --out runs/demo-001/bent_plate.png \
  --title "Synthetic plate: known surface"
```

The renderer outputs four fixed views (front XZ, side YZ, top XY and isometric), with shared world-space scale, a reference row, medial-only row, and translucent overlay. Optional `--reconstruction` adds a reconstructed mesh row. The `.ma` reader retains radii but the initial renderer does not draw spheres/cones/slabs or infer thickness; it displays center geometry only. It uses painter depth sorting, not a true z-buffer. Geometry must already share a coordinate frame: it deliberately does not guess a registration or apply independent auto-normalization. Convert tetrahedral meshes to surface meshes before rendering. OBJ/PLY surface loaders may discard standalone line elements, so provide medial geometry as `.ma`.

Pre-generated analytic fixtures and preview PNGs are in `examples/`. The bent plate is an intentionally coarse, vertically extruded trapezoid. The synthetic curve has an elliptical tube cross-section; its `.ma` radii are indicative, not a maximal-inscribed-sphere solution.

## 3. CUDA experiments

Keep external research implementations separate from the CPU core. See [MATTopo setup notes](docs/mattopo.md) and [research protocol](docs/research.md). No MATTopo source, build or CUDA code is bundled; the published implementation is GPL-3.0. The local comparison used an RTX 4080 under WSL2 with CUDA 12.2. [Measured build and execution](experiments/phase1/README.md)

```text
inventory/                 immutable original data store
src/                       C++17 CLI and medial geometry operations
tools/inventory.py         append-only specimen repository
tools/render.py            headless CPU visualization
tests/                     reproducibility and inventory tests
examples/                  synthetic controls and report images
docs/                      experimental handoff and CUDA setup
runs/                      derived geometry and run manifests (ignored by Git)
third_party/               optional external research code (ignored by Git)
```

## Phase 0 completed (v0.3)

The accepted dataset is `benchmarks/phase0-v2`. It contains all 96 benchmark OBJ files, provenance, normalization transforms, measured errors, `manifest.json`, `summary.csv`, `acceptance.json`, `overview.png` and `anatomical-inventory.png`. All 48 anatomical and 48 synthetic variants passed. Original atlas STLs are in `inventory/objects/`; no source repairs were needed. First-run failure reports are retained under `benchmarks/history/` rather than bundling duplicate meshes. Phase 1 CPU baselines are now implemented; see below.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
python -m pip install -r requirements-phase0.txt
python tools/inventory.py verify --require-all
python tests/test_phase0.py
ctest --test-dir build -C Release --output-on-failure
python tools/phase0.py --out runs/phase0-reproduction --require-all --samples 1024
python tools/phase0_acceptance.py --dataset runs/phase0-reproduction --out runs/phase0-reproduction/acceptance.json
python tools/render_inventory.py --dataset runs/phase0-reproduction --out runs/phase0-reproduction/anatomical-inventory.png
```

`aflab_intersections` is a C++17 BVH triangle intersection diagnostic, built by CMake. If using a custom build directory, set `AFLAB_INTERSECTIONS` to its executable path. It is not an exact-predicate certificate. The approximate isotropic remesher runs on CPU with stage-level topology/intersection rejection. The experiment runner rejects intentionally damaged inputs unless explicitly permitted. See [Phase 0 protocol](docs/phase0.md) and `benchmarks/phase0-v2/acceptance.json` for measured limits and Phase 1 provisional thresholds. All implementation and validation here ran on Linux; Windows compilation remains untested.

## Phase 3 simplification

The [unguided E07–E13 results](docs/phase2-results.md) cover E07–E13 on CGAL graphs and MATTopo sheets. The combined rule kept the controlled long ridge and both measured openings at half the original vertex count. It failed small-bump rejection and the fidelity limits on seven of eight baselines. [Illustrated web report](docs/phase2-results.html) · [Measurements](benchmarks/phase2/summary.csv)

## Phase 1 extraction comparison

The [decision report](docs/phase1-decision.md) gives the measured outcomes, [visual comparisons](benchmarks/phase1-comparison/anatomy.png) and the extraction qualification. The [reproduction guide](experiments/phase1/README.md) covers the upstream executables, measured configurations and evidence archives.

### Historical CPU baseline (v0.4)

See [Phase 1 research report](docs/phase1.md). The 26 CPU runs cover cMCF+graph and raw interior Voronoi on the eight original controls/specimens, and both methods on five isotropic-remesh variants. These are **not** the official CGAL or MATTopo outputs. The original inventory and the accepted Phase 0 dataset are unchanged.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j2
python -m pip install -r requirements-phase0.txt
python tests/test_phase1.py
python tools/phase1_batch.py --out runs/phase1-baseline --jobs 2
python tools/phase1_batch.py --out runs/phase1-remesh --specimens rib femur scapula pelvis bent_plate --variant isotropic_remesh --jobs 2
python tools/phase1_analyze.py --run runs/phase1-baseline --out runs/phase1-analysis
python tools/phase1_sheet_view.py --run runs/phase1-remesh --out runs/phase1-analysis/sheets.png
build/aflab_homology runs/phase1-remesh/voronoi/pelvis/result.ma
```

The batch runner currently targets the Linux/WSL single-config CMake build layout. Use the `.ma` geometry, stage `.npy` arrays, surface correspondences and run logs in `benchmarks/phase1-cpu-baseline` and `benchmarks/phase1-cpu-remesh`. Combined metrics and visual reports are in `benchmarks/phase1-cpu-analysis`. Official CGAL, MATTopo, Q-MAT and MATFP outcomes are in the [completed comparison](docs/phase1-decision.md).
