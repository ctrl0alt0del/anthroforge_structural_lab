# Phase 3.1 · Simplifying the extracted medial sheet

The current simplifier runs directly on the original MATTopo extraction and uses one shape tolerance. See the [algorithm and reproducible benchmark](CURRENT-SHEET.md) and [four-specimen atlas](../../docs/current-sheet.html).

The [curve-based reconstruction experiment](RIM-NETWORK.md) traces the actual rim and junction edges, simplifies them in 3D and fits the incident sheet patches. The viewer includes both earlier meshes and all five cleanup scales. [Compare the stages](../../docs/rim-network.html)

The follow-up allows the rim to enclose the original footprint. At the 2% setting the quadric 3D collapse kept 1,561 scapula faces and 2,390 hip faces. The comparison includes edge-on coverage, opening loss, a single-sheet outline and the earlier strict results. [Enclosure experiment](ENCLOSURE.md) · [Interactive views](../../docs/sheet-enclosure.html)

The target is the fewest triangles observed at a fixed tolerance for the **same** MATTopo sheet, including its open rims, the curves along which sheets join, and the medial radius. The model being simplified is the extracted structure. The Phase 2 patches live on the bone surface and are separate from the sheet's native junctions. [Interactive comparison](../../docs/phase3-1.html) · [All measurements](../../benchmarks/phase3-1/matrix.csv) · [Full-precision medial meshes](../../benchmarks/phase3-1/geometry.zip) · [Hashes and native process exits](../../benchmarks/phase3-1/manifest.json)

The scapula starts with 4,831 faces, 1,738 open rim edges and 1,438 edges shared by at least three faces. The hip bone starts with 4,871 faces, 1,743 rim edges and 1,722 junction edges. The accepted CGAL rib (196 edges) and femur (150 edges) have zero sheet faces. Each of the four approaches ran at 0.5%, 1% and 2% of the source bone's bounding-box diagonal on each sheet. Six additional runs combine two of their rules. Independent generation reproduced all 30 candidate files byte for byte.

## Results

| Tolerance | Fewest passing scapula faces observed | Fewest passing hip faces observed |
|---|---|---|
| 0.5% | 4,277 combined | 4,545 combined |
| 1% | 3,884 combined | 4,248 combined |
| 2% | 3,422 Vivodtzev variant | 3,996 combined |

At 1%, the combined rule reduced face count by 19.6% on the scapula and 12.8% on the hip. The archived E11 25%-centres output lost 10.38% of the original scapula's projected sheet area in the reference view. The combined output lost 0.31% in that view. The corresponding hip measurements were 10.20% and 0.25%. The combined outputs had zero detected crossings, compared with 31 and 73 for E11. Preserving every small branch and junction gives a modest reduction even across the large, nearly flat blade. These runs provide feasible face counts. The global minimum and the geometric effect of deliberately deleting whole branches remain open.

## What the four arms execute

| Research | Executable used here | What happened at 1% |
|---|---|---|
| Cohen et al., *Simplification Envelopes* | Modern envelope-based adaptation using WildMeshing 2.0.0 QSlim with surface and boundary envelope predicates. A one-vertex target lets the available collapses run to exhaustion. New radii use barycentric interpolation on the nearest original triangle. | Fewest faces among the four on the scapula. Rim deviations reached 12.13% on the scapula and 6.66% on the hip. Both had crossings. [Paper](https://www.cs.umd.edu/~varshney/papers/simp_env.pdf) · [Implementation](https://wildmeshing.github.io/wildmeshing-toolkit/tutorials/qslim/) |
| Vivodtzev, Bonneau & Le Texier, *Topology-preserving simplification of 2D nonmanifold meshes with embedded structures* | Lab adaptation of the stratified link test with native rim and junction curves, fixed higher-order singularities and endpoint quadric costs. Irregular and disconnected vertex stars receive conservative protection. | Zero crossings on both. Scapula rim deviation was 1.22% and hip rim deviation was 2.06%. The quadric cost alone did not impose the requested geometric bound. [Author paper](https://fabien-vivodtzev.github.io/pdf/revue-2005-vivodtzev-Article_Topology-preservingSimplificat.pdf) |
| Hu et al., *Error-Bounded and Feature Preserving Surface Remeshing with Minimal Angle Improvement* | Author kernel. The whole complexes fail the CGAL manifold reader. For the comparison, we cut at non-manifold edges, fixed patch borders and native seam coordinates, ran initial coarsening with relocation and post-collapse flips disabled, and rejoined shared source indices. | Scapula had 16 eligible patches out of 1,287, with one native failure. Hip had 17 out of 1,586, with two failures. Ineligible and failed patches kept their source faces. Both assembled outputs had crossings despite matching outer rims. [Paper](https://arxiv.org/abs/1611.02147) · [Pinned author source](https://github.com/KaimoHu/2019_CGALRemeshing/tree/535ad6b266c5cd5550e17a18d2c56cf0bd0f0c51) |
| Guéziec, *Locally toleranced surface simplification* | Conservative lab adaptation. It accumulates endpoint travel and scalar changes along each collapse history. The scalar is the medial radius. Endpoint placement replaces the paper's more permissive local construction and volume-preserving placement. | Zero crossings on both. The junction error reached 12.13% on the scapula and 4.52% on the hip. Local scalar and displacement bounds alone can allow the wrong sheet connections to survive. [IBM Research paper](https://research.ibm.com/publications/locally-toleranced-surface-simplification) |

The supplementary **combined** arm orders and limits endpoint contractions using the Guéziec variant and applies the Vivodtzev variant's junction eligibility rule. All three lab contraction arms also use the existing link and orientation checks and repeat a run with colliding regions locked when the final intersection detector finds crossings. One geometric policy and one set of thresholds is used across both specimens.

## Measurements and controls

- We independently reload every serialized model. We sample vertices, edges and triangle interiors in both directions on a barycentric lattice with maximum interval 0.25% of the bone diagonal, then find the closest point on the other set of triangles. The scalar comparison uses the interpolated medial radii at the two locations. The measured maxima can underestimate continuous error.
- Open rims have one incident face. Junctions have more than two. We measure two-way distance to the corresponding curve type, then match arcs by endpoint correspondence and incident-face count. Parallel arcs use a minimum-total-cost assignment. A failed bijection or unmatched arc fails the screen.
- A geometric pass requires all four errors and the matched-arc error within the chosen tolerance, equal mod-2 Betti numbers, zero newly isolated points or free edges, and zero detected triangle crossings. The existing structural lab executable provides the crossing counts. Abstract homology alone does not establish embedded equivalence.
- The projected losses and gains use filled triangle masks in the archived atlas camera at 1,184 × 800 pixels. They report fractions of the original mask. The independent 216-grid solid intersection over union uses the represented volume of the original medial model. Both measurements supplement the 3D screen.
- At 1% the envelope method took a simply connected planar disk from 648 to 21 faces with 0.74% measured rim deviation and zero crossings. On the largest cut scapula patch it went from 889 to 65 with 12.72% rim deviation. Hu's full native pipeline reduced its bundled example from 168 to 90 faces. On each full bone sheet the headless reader returned exit 3, and on each largest bone patch the full native pipeline terminated with signal 11. The manifest records the separate native controls and per-level coarsening failures.

## Reproduce

Use the lab's prepared Python 3.10 environment, original local inventory, archived Phase 3 benchmark and Release analysis binaries. Native compilation used GCC 11, CGAL 5.4, system GMP/MPFR and GL development headers in the existing WSL distribution. WildMeshing's Python wheel is MIT licensed. The libigl bindings identify MPL 2.0. The upstream Hu kernel headers declare GPL-3.0-or-later. The checked-in adapter contains our own driver and patch script. It builds the external checkout in a disposable directory. The patch qualifies dependent C++ names for GCC, fixes the random seed at 3101 and adds the opt-in seam constraint for partial coarsening.

From the repository root in PowerShell, create a fresh directory and prepare the tools.

```powershell
$w = 'runs/phase31-reproduction'
$py = '.\.venv\Scripts\python.exe'
$src = 'experiments/sheet_simplification'
New-Item -ItemType Directory -Path $w
uv pip install --python $py --no-deps --target "$w/deps" wildmeshing==2.0.0 libigl==2.6.3
$env:PYTHONPATH = (Resolve-Path "$w/deps").Path
git clone https://github.com/KaimoHu/2019_CGALRemeshing "$w/hu"
git -C "$w/hu" checkout 535ad6b266c5cd5550e17a18d2c56cf0bd0f0c51
& $py "$src/prepare_hu.py" "$w/hu"
wsl -d AFStructuralLab -- g++ -O1 -DNDEBUG -std=c++17 -I "$w/hu/src" "$src/hu_driver.cpp" -lgmp -lmpfr -lGL -o "$w/hu_cli"
wsl -d AFStructuralLab -- "$w/hu_cli" "$w/hu/data/u.off" "$w/hu-author-control.off" 1 native
```

Run two independent generations. The three tolerances are generated together. Publication records their byte-for-byte comparison. The generated ZIP has deterministic member timestamps.

```powershell
foreach ($run in @($w, "$w/replay")) {
    & $py "$src/hu.py" $run
    foreach ($bone in @('scapula', 'pelvis')) {
        wsl -d AFStructuralLab -- python3 "$src/hu_jobs.py" "$w/hu_cli" "$run/$bone"
        foreach ($method in @('Cohen', 'Vivodtzev', 'Hu', 'Gueziec', 'Combined')) {
            & $py "$src/generate.py" $run $bone $method
        }
    }
}
foreach ($bone in @('scapula', 'pelvis')) {
    & $py "$src/sheet_evaluate.py" $w $bone
}
& $py "$src/controls.py" $w
& $py "$src/publish.py" $w
```
