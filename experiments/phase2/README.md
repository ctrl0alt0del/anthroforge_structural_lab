# Reproduce the unguided simplification comparison (current Phase 3)

Run from the Structural Lab repository root. The [results](../../docs/phase2-results.md) report the decision, and the [protocol](protocol.json) gives the budgets and tolerances. The [Phase 1 toolchain and pinned dependencies](../phase1/README.md) are prerequisites. The historical E07–E13 runner uses the lab's existing volume evaluator, homology executable, Python environment and patched MATTopo build. The input-preparation commands below target Windows and the project-local `AFStructuralLab` WSL distribution.

## Recover the measured runs

Verify the archives before unpacking. In a fresh checkout, unpack every archive into the repository root. Their members start with `runs/`. Original atlas STL files stay in the local inventory. All surfaces needed to replay these measurements are either tracked benchmark OBJs or included in the inputs archive.

```powershell
python tools/phase2_archive.py --verify
Get-ChildItem benchmarks/phase2/archives/*.zip | ForEach-Object { python -m zipfile -e $_.FullName . }
python tools/phase2_gates.py runs/phase2-final runs/phase2-gate-replay.json
python tools/phase2_tables.py runs/phase2-final runs/phase2-table-replay
python tools/phase2_repeat.py runs/phase2-final runs/phase2-inputs-full runs/phase2-fresh-repeat build/Release/aflab_homology.exe
```

The repeat command requires a new destination. It starts the scapula and ridged-plate analyses from the aligned medial inputs, recomputes the scale axes and all five score vectors, compares the full numeric arrays and verifies every derived mesh hash and both evaluation grids.

## Run from the benchmark surfaces

Use a clean run directory for a new experiment. The commands below use the published run names and assume these directories have not been unpacked. Build the Release configuration first. CGAL uses the Phase 1 extractor. MATTopo uses the repaired primary quality-tetrahedralization pipeline on the RTX 4080. Extract all perturbations before starting the five matched MATTopo controls to keep the GPU jobs sequential. The stored input indexes record the success or failure of each extraction.

```powershell
cmake -S . -B build
cmake --build build --config Release
python -m pip install -r experiments/phase1/requirements.txt
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:VTK_SMP_MAX_THREADS='2'
$homology='build/Release/aflab_homology.exe'
python tools/phase2_inputs.py runs/phase2-inputs-full
python tools/phase2_inputs.py runs/phase2-matched-inputs --matched
python tools/phase2_suite.py runs/phase2-final runs/phase2-inputs-full baseline --homology $homology --jobs 3
python tools/phase2_suite.py runs/phase2-final runs/phase2-inputs-full controls --homology $homology --jobs 3
python tools/phase2_suite.py runs/phase2-final runs/phase2-matched-inputs controls --homology $homology --jobs 3
python tools/phase2_length_check.py runs/phase2-final --homology $homology
python tools/phase2_power_axis.py runs/phase2-final
wsl -d AFStructuralLab -- bash experiments/phase2/run_qmat.sh runs/phase2-final /opt/aflab/QMAT/build/QMAT
python tools/phase2_tables.py runs/phase2-final benchmarks/phase2 --measure-qmat $homology
python tools/phase2_gates.py runs/phase2-final benchmarks/phase2/gates.json
python tools/phase2_figures.py runs/phase2-final benchmarks/phase2
python experiments/phase2/illustrations.py runs/phase2-final benchmarks/phase2
python experiments/phase2/method_comparison.py runs/phase2-final benchmarks/phase2
python tools/phase2_repeat.py runs/phase2-final runs/phase2-inputs-full runs/phase2-final-repeat $homology
python tools/phase2_archive.py
python -m pip install markdown-it-py
python experiments/phase2/render_report.py
```

Raw extractor outputs and extraction logs, tetrahedra, mappings and surface-frame checks are stored alongside the perturbation inputs. Each final case includes the original medial complex, contraction histories, score arrays, scale-axis ball clouds and case measurements. The Q-MAT folders contain the measured output and invocation logs. The manifest records SHA-256 for every evidence archive and normalized-LF experiment source. Local `.ma` files store center coordinates, radius, edges and triangles. Contraction history rows are source and surviving vertex IDs in original index space.

The baseline size sweep runs at 75%, 50% and 25%. All half-budget meshes pass through the same 75% checkpoint before reaching 50%, including single-budget holdouts. A finished case resumes from its record. Use a fresh output directory after changing code, input or protocol. SAT uses native benchmark-frame grids at 96/144 samples per diagonal. Mesh fidelity uses the benchmark PCA-frame grids at 144/216. Compare SAT scale factors within their own grid.

BodyParts3D anatomy and its derived geometry carry the [inventory attribution](../../inventory/ATTRIBUTION.md).
