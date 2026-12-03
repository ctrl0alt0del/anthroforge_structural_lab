# Phase 3.1 · Small islands and zigzag curves

This study starts from the archived 5% rim-network sheets and tests two independent editing parameters. Four island diameters (off, 4%, 8%, 12%) and three curve deviations (off, 0.75%, 1.5%) ran on the scapula and hip, with and without a three-view footprint limit. Percentages for length use the bone bounding-box diagonal. All 48 outputs, curve mappings and score records matched an independent replay. [Interactive comparison](../../docs/detail-cleanup.html) · [Experiment matrix](../../benchmarks/phase3-1/detail-cleanup.json) · [Full-precision geometry and curves](../../benchmarks/phase3-1/detail-cleanup.zip)

![5% input beside the footprint-limited result, first for the scapula and then for the hip](../../benchmarks/phase3-1/detail-cleanup.png)

## What changed on the two specimens

| Specimen and stage | Sheet faces | Small islands | Unique curve controls | Turns over 45° on long paths | Original edge-on A area missing |
|---|---:|---:|---:|---:|---:|
| Scapula, 5% starting sheet | 641 | 4 | 346 | 97 | 10.34% |
| Scapula, 8% diameter only | 524 | 0 | 247 | 83 | 11.33% |
| Scapula, 1.5% curve fit only | 641 | 4 | 295 | 84 | 11.41% |
| Scapula, both | 524 | 0 | 201 | 70 | 11.15% |
| Hip, 5% starting sheet | 714 | 2 | 359 | 140 | 10.34% |
| Hip, 8% diameter only | 531 | 0 | 211 | 82 | 11.39% |
| Hip, 1.5% curve fit only | 714 | 2 | 319 | 121 | 11.13% |
| Hip, both | 531 | 0 | 176 | 69 | 11.77% |

All table entries use the footprint limit. A small island in the counts is a connected component of rim and junction edges at most 8% of the diagonal across, irrespective of the selected diameter or number of edges. The two original hip groups contain 7 and 12 marked edges, placing both above the old cutoff. The six original island groups lost every marked edge. Both selected meshes have one connected wire network. Connected branches can still make small triangular excursions. At these settings, increasing the diameter to 12% produced the same geometry and controls.

The fit-only comparison uses exactly the same paths before and after fitting on each retained sheet. After pruning, the longest scapular rim went from 38 points to 32 controls and its longest junction went from 16 to 12. The corresponding hip paths went from 18 to 15 and 20 to 15. The number of triangles only changes during patch removal. The interior triangles sample straight fitted segments through exported interpolation weights.

The combined result lost 0.84%, 1.97% and 1.24% of the 5% scapula footprint in the broad and two edge-on views. The hip lost 1.95%, 1.99% and 1.87%. Maximum sampled position and medial-radius errors against the original MATTopo sheets were 3.31% and 3.23% for the scapula and 3.88% and 3.16% for the hip. All 48 candidates retained the original mod-2 Betti numbers and had zero detected crossings. The limb anatomy and individual feature identities have no independent annotations in this test.

## How the edits work

1. Trace components of native one-face rim edges and three-or-more-face junction edges. Cut the faces at non-two-face edges to identify attached pages. Consider the Euclidean diameter of each page using the maximum distance between its vertices. Give small disconnected wire groups first access to the area budget. Small terminal pages connected to the main network are also eligible.
2. Remove a regular disk only when its attachment to the rest is a single point or tree. Compare sampled positions and medial radii across the page to a two-ring connected carrier neighborhood within 3% of the diagonal. Deleting a page can reveal a new rim. Recompute candidates until stable. Global homology and triangle crossing checks follow. A hole surrounded by carrier faces fails the disk removal test.
3. Trace curves through ordinary two-valent vertices; pin attachment points and corners sustained at two physical scales. Round unpinned samples within half the requested deviation, then use dynamic programming to find the fewest vertex-to-vertex chords feasible on each pinned interval. Fit positions and medial radii with the same arc-length weights. Split proposed chords when the mesh would fold, cross or exceed the footprint budget. The 3D chord error uses the same maximum-deviation idea as polyline simplification. This is the lab’s own implementation on shared 3D sheets. [CGAL polyline cost definitions](https://doc.cgal.org/latest/Polyline_simplification_2/index.html)
4. For the footprint-limited run, compare triangle-union areas against the 5% baseline in three fixed projections. Allow 1.2% loss and gain per view for general patch removal. Newly exposed isolated groups may use the remaining budget before fitting. The final loss and gain bounds are each 2% per view. Other camera angles have no area guarantee. Independently compare the meshes in both directions to the 5% input and original using a maximum sample spacing of 0.25% of the diagonal.

The unrestricted 8%/1.5% runs produced 468 scapula and 473 hip faces. Their first edge-on views lost 20.72% and 15.04% of the original footprints. In an earlier bounded run, applying the general 1.2% limit to the final isolated hip flap retained it. Removing it used 1.24% of the broad-view baseline area and stayed within the 2% final budget. The final dedicated pass gives that island priority. The widest local error and a projected area percentage measure different quantities.

## Replay

Use the lab’s Windows Release tools and Python 3.10 environment with NumPy, SciPy and trimesh. The experimental geometry dependencies install into a disposable directory. Run from the repository root.

```powershell
$w = 'runs/detail-cleanup-replay'
$src = 'experiments/sheet_simplification'
$py = '.\.venv\Scripts\python.exe'
uv pip install --python $py --no-deps --target "$w/deps" shapely==2.1.2 libigl==2.6.3
$env:PYTHONPATH = (Resolve-Path "$w/deps").Path
foreach ($bone in @('scapula','pelvis')) {
    foreach ($run in @('primary','repeat')) {
        & $py "$src/detail_run.py" "$w/$run" $bone
    }
    foreach ($run in @('qualified','qualified-repeat')) {
        & $py "$src/detail_run.py" "$w/$run" $bone --guarded
    }
}
& $py "$src/detail_publish.py" $w
```

Each mesh in the ZIP has an adjacent JSON file. Vertex and face maps point into the archived 5% sheet. Each curve lists its incident-face count, ordered control vertex IDs, and the mesh vertices and interpolation weights for every chord. The tests reconstruct their 3D positions and radii from those controls and verify that every native rim and junction edge appears exactly once.
