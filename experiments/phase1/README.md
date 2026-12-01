# Reproduce the Phase 1 comparison

The CPU core, Python evaluator and research executables are separate builds. The eight inputs are the normalized, accepted `baseline.obj` meshes under `benchmarks/phase0-v2/meshes`. Each `source.json` stores the source-space inverse transform. Keep the original inventory local and verify it with `python tools/inventory.py verify --require-all`.

For the subsequent graph-guided reconstruction test, see the [CGAL loft results and replay commands](../../docs/cgal-guided-loft.md).

## Inspect the recorded run

The per-specimen archives in `benchmarks/phase1-comparison/archives` contain project-relative paths. Extract them at the root of a **fresh checkout**. This restores captured geometry, correspondence maps, stages and execution logs. Raw and processed mixed-dimensional outputs each have a `result.ma`. CGAL supplies a map to the original vertices at every stage. Sampled Voronoi supplies the sites and pole correspondence. Q-MAT, MATFP and MATTopo have no equivalent complete input-vertex map in these exports. Input tetrahedra are regenerable from the recorded boundary and tetrahedralization hashes. Pass `--homology build/Release/aflab_homology.exe` on Windows or `--homology build/aflab_homology` in a single-config Linux build.

```sh
# From a fresh repository root with Python 3.10 and a C++17 toolchain.
python -c "from pathlib import Path; from zipfile import ZipFile; [ZipFile(p).extractall() for p in Path('benchmarks/phase1-comparison/archives').glob('*.zip')]"
python -m pip install -r experiments/phase1/requirements.txt
python tools/phase1_verify.py
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release -j 2
python tools/phase1_compare.py runs/phase1-final runs/recheck --homology build/aflab_homology
python tools/phase1_compare.py runs/phase1-batch runs/recheck --specimen scapula --homology build/aflab_homology
python tools/phase1_overview.py
```

Point the comparison runner at `benchmarks/phase1-cpu-baseline`, `benchmarks/phase1-cpu-remesh`, `runs/phase1-sampling` or `runs/phase1-official` to reproduce their respective measurements. Use a separate output directory for remeshed inputs. The runner checks both input hashes before reusing a measurement. The batched ring repeat has its own directory under `benchmarks/phase1-comparison/repeat`.

## Rebuild the upstream programs

The published tool revisions and MATFP external dependency commits are recorded in [upstream.json](upstream.json). The measured Linux environment used Ubuntu 22.04 under WSL2, GCC 11, CGAL 5.4, Eigen 3.4, CUDA 12.2 and an RTX 4080. Debian development dependencies include `build-essential ninja-build libboost-all-dev libcgal-dev libeigen3-dev libgmp-dev libmpfr-dev freeglut3-dev libglfw3-dev libxrandr-dev libxinerama-dev libxcursor-dev libxi-dev libgl1-mesa-dev`. The extractor build needs the CUDA toolkit and cuBLAS development headers. MATFP was configured with CMake 3.31.8. Upstream license terms and their dependencies apply independently to these optional tools.

```sh
ROOT=$PWD
EXT=/opt/aflab-reproduction  # choose a writable empty directory on Linux storage
python3 experiments/phase1/checkout.py "$EXT" --historical-clipping
cmake -S experiments/cgal -B "$EXT/cgal-build" -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build "$EXT/cgal-build" -j2
cmake -S "$EXT/QMAT" -B "$EXT/QMAT/build" -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build "$EXT/QMAT/build" -j2
cmake -S "$EXT/MATFP" -B "$EXT/MATFP/build" -G Ninja -DAUTO_DOWNLOAD=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build "$EXT/MATFP/build" --target MATFP MATFP_PRE -j2
export PATH=/usr/local/cuda-12.2/bin:$PATH
cmake -S "$EXT/MATTopo" -B "$EXT/MATTopo/build" -G Ninja -DAUTO_DOWNLOAD=OFF -DCMAKE_BUILD_TYPE=Release -DCUDA_TOOLKIT_ROOT_DIR=/usr/local/cuda-12.2
cmake --build "$EXT/MATTopo/build" --target MATTOPO -j2
```

The Q-MAT patch fixes Linux includes and linkage. The MATFP patch calls the upstream stages in their UI order, captures both sides of thinning, fixes borrowed-object destruction and invalidation while adding sharp-edge spheres, and handles an empty sharp-edge set. A rebuilt ring replay matched every vertex, edge and face of both exports when compared by centre and radius, allowing element reordering. The MATTopo and libmat patches capture the raw 3-complex before thinning, record the source transform, remove the GUI wait and fix invalid ownership, missing return values and storage that scaled quadratically in vertices. Boolean candidate flags use one byte and a debug-only host copy is omitted. The optional [batch transfer patch](patches/libmat-batches.patch) processes disjoint ranges of GPU threads and collects their outputs in the original order. It leaves the clipping predicates, tetrahedra, initial sphere budget and thinning threshold unchanged.

## Regenerate the geometry

Run these commands from a fresh checkout with empty output directories. The measured WSL setup used Linux executables for extraction and Windows Python for evaluation. Keep the binary, input and output paths on the same side of the WSL boundary within each command.

```sh
python tools/phase1_sampling.py runs/phase1-sampling
bash experiments/phase1/run_cgal_qmat.sh cgal "$EXT/cgal-build/aflab_cgal"
bash experiments/phase1/run_cgal_qmat.sh qmat "$EXT/QMAT/build/QMAT"
bash experiments/phase1/run_medial.sh matfp "$EXT/MATFP/build/MATFP"
for source in benchmarks/phase0-v2/meshes/*/baseline.obj; do
  name=$(basename "$(dirname "$source")")
  python tools/phase1_cgal_results.py "$source" "runs/phase1-official/cgal/$name"
  python tools/phase1_frames.py matfp "runs/phase1-official/matfp/$name"
  mkdir -p "runs/phase1-official/mattopo/$name"
  python tools/phase1_tetrahedra.py "$source" "runs/phase1-official/mattopo/$name/quality.msh"
done
for name in ring bent_plate branch curved_tube rib femur pelvis; do
  bash experiments/phase1/run_topo.sh "$name" "$EXT/MATTopo/build/bin/MATTOPO" "$EXT/ordinary"
  python tools/phase1_frames.py mattopo "runs/phase1-final/mattopo/$name"
done
git -C "$EXT/MATTopo/extern/libmat" apply "$ROOT/experiments/phase1/patches/libmat-batches.patch"
cmake --build "$EXT/MATTopo/build" --target MATTOPO -j2
bash experiments/phase1/run_topo.sh ring "$EXT/MATTopo/build/bin/MATTOPO" "$EXT/batched" runs/phase1-batch
python tools/phase1_frames.py mattopo runs/phase1-batch/mattopo/ring
# The recorded primary scapula run returns 1 during thinning, after both raw exports.
bash experiments/phase1/run_topo.sh scapula "$EXT/MATTopo/build/bin/MATTOPO" "$EXT/batched" runs/phase1-batch
python tools/phase1_frames.py mattopo runs/phase1-batch/mattopo/scapula --raw-only
case_dir=runs/phase1-official/mattopo/scapula
python tools/phase1_tetrahedra.py benchmarks/phase0-v2/meshes/scapula/baseline.obj "$case_dir/input.msh" --options pYQ
bash experiments/phase1/run_topo.sh scapula "$EXT/MATTopo/build/bin/MATTOPO" "$EXT/boundary" runs/phase1-sensitivity "$PWD/$case_dir/input.msh"
python tools/phase1_frames.py mattopo runs/phase1-sensitivity/mattopo/scapula
python tools/phase1_compare.py runs/phase1-sensitivity runs/sensitivity-check --homology build/aflab_homology
```

The ordinary scapula allocation failure is preserved in its specimen archive. GNU time reports wall time and peak process RSS. The MATFP timing starts after preprocessing, and RSS excludes GPU memory. The per-run `frame.txt` and aligned exports allow reconstruction on the original benchmark grid. Re-execution can change timestamps or element order. Artifact SHA-256 values identify the recorded run. The aggregate CSV and experiment matrix use those recorded results.

## Replay the repaired scapula extraction

The original comparison above uses the historical clipping predicate. For the corrected run, start in the repository root. Use the saved primary `runs/phase1-official/mattopo/scapula/quality.msh` or regenerate it with the default `tools/phase1_tetrahedra.py` command above. The hash check below identifies the exact input. The old and new CUDA fixture builds can also be compared by running the fixture command against each libmat checkout. The historical fixture exits 1 with six missing pairs of endpoints. The corrected fixture exits 0 with two endpoints in all 18 checks.

```sh
ROOT=$PWD
EXT=/opt/aflab-power-clip-reproduction  # fresh Linux directory
export PATH=/usr/local/cuda-12.2/bin:$PATH
python3 experiments/phase1/checkout.py "$EXT"
LIB="$EXT/MATTopo/extern/libmat"
git -C "$LIB" apply "$ROOT/experiments/phase1/patches/libmat-batches.patch"
cmake -S "$EXT/MATTopo" -B "$EXT/MATTopo/build" -G Ninja -DAUTO_DOWNLOAD=OFF -DCMAKE_BUILD_TYPE=Release -DCUDA_TOOLKIT_ROOT_DIR=/usr/local/cuda-12.2
cmake --build "$EXT/MATTopo/build" --target MATTOPO -j2
nvcc -O3 -DNDEBUG --use_fast_math -arch=sm_89 -I"$LIB/include" -I"$LIB/src/rpd3d" -I/usr/include/eigen3 experiments/phase1/test_power_clip.cu -o "$EXT/test-power-clip"
"$EXT/test-power-clip"
echo '9d0ffb4eaf0c3841aec28fe28e40817f12b51aeb360b1efb08a855b6a9f29312  runs/phase1-official/mattopo/scapula/quality.msh' | sha256sum -c -
for name in scapula femur ring; do
  bash experiments/phase1/run_topo.sh "$name" "$EXT/MATTopo/build/bin/MATTOPO" "$EXT/serial" runs/phase1-clip-verified
  python tools/phase1_frames.py mattopo "runs/phase1-clip-verified/mattopo/$name"
  build/aflab_homology "runs/phase1-clip-verified/mattopo/$name/result.ma"
done
```

The [repair record](../../benchmarks/mattopo-power-clip/results.json) lists the inputs, geometry hashes and topology. Each ZIP alongside it contains the corresponding raw complex, thinned mesh, aligned exports and run logs.

## Regenerate the illustrated web report

Open `docs/phase1-report.html` directly in a browser for the offline edition. To rebuild it, restore the evidence archives as described above, then run these commands from the repository root in the Phase 1 Python environment.

```sh
python tools/phase1_web/figures.py
python tools/phase1_web/build.py
```

The figure generator derives both views from each reference specimen’s principal axes and uses one orthographic camera per view for all stages. For each nonempty reconstruction it checks the occupied-voxel count against the finer recorded measurement. The standalone build embeds the figures and data. For a static web server, pass `--site <output-directory>` to the second command to write an index and separately loadable images. Both editions link to the same pinned research records.
