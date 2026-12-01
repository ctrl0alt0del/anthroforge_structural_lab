# MATTopo GPU execution

The [measured build and run instructions](../experiments/phase1/README.md) cover the RTX 4080, pinned MATTopo and libmat revisions, CUDA 12.2, TetGen and the optional batched transfer path. GPU extraction ran on all eight specimens. The [decision report](phase1-decision.md) records the historical failure, the alternative tetrahedralization and the [verified GPU clipping repair on the original input](phase1-decision.md#repair-and-verification-on-the-original-scapula).

## Original setup notes from the imported handoff

Upstream: https://github.com/ningnawang/MATTopo (GPL-3.0)
Build configuration: https://github.com/ningnawang/MATTopo/blob/master/CMakeLists.txt
Tetrahedralization: https://github.com/wildmeshing/fTetWild
CUDA on WSL: https://docs.nvidia.com/cuda/wsl-user-guide/index.html
GPU compute capabilities: https://developer.nvidia.com/cuda/gpus

The upstream target declares CXX and CUDA, uses `find_package(CUDA REQUIRED)`, and links CUDA, cuBLAS and libmat's GPU RPD libraries. The presence of a `cpu_fallback` library does not establish a standalone CPU-only MATTopo build. LibMAT has some CPU-only components, but replacing the CUDA RPD pipeline would be a separate research effort.

Recommended local setup for the RTX 4080: WSL2 Ubuntu with a Windows NVIDIA driver, Linux CUDA Toolkit 12.2 or a compatible 12.x version, CMake, GCC, CGAL and Eigen. The published project was tested under Ubuntu 20.04 with CUDA 11.8 or 12.2. Match the upstream dependency/toolchain requirements first; avoid upgrading to a new major CUDA version without checking compatibility. Install **only** the toolkit inside WSL, not a Linux NVIDIA display driver.

Initial checks inside WSL:

```sh
nvidia-smi
nvcc --version
cmake --version
```

Clone MATTopo as a separate external tool. Follow upstream's dependency instructions and record the exact Git revision. Its CMake file currently explicitly sets architectures 61 and 75. RTX 4080 is Ada, compute capability 8.9. If necessary, set the architecture list to include 89 in the external checkout (the explicit setting may override a command-line default); check libmat's own build configuration too. This is a proposed compatibility adjustment, not a tested patch.

For an organic specimen, the documented CLI is:

```sh
/path/to/MATTopo/build/bin/MATTOPO specimen.msh 2048 non_cad 0.1
```

Here 2048 spheres and thinning threshold 0.1 are example starting settings; they are not tuned for our data. Start with a small mesh; the upstream program also opens a Polyscope GUI, so GUI/WSLg or a headless adaptation may be necessary. It writes `.ma` and `.ply` under `out/mat/` relative to the working directory. Use an independent run directory for each invocation, not the immutable inventory. The input is a tetrahedral `.msh` (use fTetWild and confirm the actual supported file format).

Preserve surface mesh, tet mesh, logs, output `.ma`, algorithm revision, preprocessing transform and parameters. Check whether the upstream tool normalizes or transforms coordinates; align its output to the reference before using the renderer. Do not silently fit a transform using ground-truth labels.

The lab can inspect and visualize a returned `.ma` immediately. Actual MATTopo build, runtime, fTetWild quality, coordinate conventions and headless integration have not been tested in the cloud.
