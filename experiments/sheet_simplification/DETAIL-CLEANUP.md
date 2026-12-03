# Phase 3.1 · Small islands and zigzag curves

This study starts from the archived 5% rim-network sheets and tests two independent editing parameters. Four island diameters (off, 4%, 8%, 12%) and three curve deviations (off, 0.75%, 1.5%) ran on the scapula and hip, with and without a three-view footprint limit. Percentages for length use the bone bounding-box diagonal. All 48 outputs, curve mappings and score records matched an independent replay. [Interactive comparison](../../docs/detail-cleanup.html) · [Experiment matrix](../../benchmarks/phase3-1/detail-cleanup.json) · [Full-precision geometry and curves](../../benchmarks/phase3-1/detail-cleanup.zip)

![5% input beside the footprint-limited result, first for the scapula and then for the hip](../../benchmarks/phase3-1/detail-cleanup.png)

## Inward notches and outward bulges

### Stronger relaxation at the four marked hip bumps

On the 473-face hip, the marked outline crosses between open rims and junctions. The earlier bump detector traced each edge type separately. The follow-up uses the four marked paths as human input and fits them in 3D using the same settings at every location. The screenshot angle is used for display and for a separate projected measurement. [Inspect all eight trials](../../docs/seam-relax.html) · [Source paths and shoulders](../../benchmarks/phase3-1/hip-seam-sites.json)

| Marked path | Previous sheet | Full strength, pinned at 1.5% | Full strength, shared at 1.5% with flap removed | Full strength, shared at 3% with flap removed |
|---|---:|---:|---:|---:|
| Right step | 2.65% | 2.65% | 1.95% | 0.49% |
| Bottom notch | 1.06% | 1.06% | 0.17% | 0.17% |
| Left spike | 3.90% | 3.89% | 2.40% | 1.87% |
| Top retained path | 2.19% | 2.19% | 1.46% | 0.20% |

Each height is the maximum sampled 3D distance to a fixed cubic Bézier guide between the shoulders, expressed as a percentage of the hip diagonal. The earlier single-rim study measured distance to a straight chord on different paths. The split comparisons in the atlas also show half strength, removal alone, and full strength with the flap retained at each limit.

![Matched hip regions in the screenshot orientation at both displacement limits](../../benchmarks/phase3-1/seam-relax.png)

The guide uses the exterior rim directions blended with the shoulder-to-shoulder direction. Editable points target positions ordered along that guide. The SLSQP solver balances the requested correction against changes to triangle edges and the motion of nearby points. Half strength requests half the correction. Full strength requests the complete correction. Points on neighbouring faces within 4% of the diagonal are eligible to accommodate the motion. Both endpoints, the supplied exterior points, point contacts and the other marked paths are fixed. Each candidate is checked against the cumulative displacement since island cleanup, both face orientations, a 10% minimum oriented triangle area relative to the bump-reduced input, and the native self-intersection check. The original radius values and interpolation weights accompany the retained mesh. The 3% setting is a separate experimental allowance. Its largest measured displacement was 2.82%. For context on constrained surface fairing, see [CGAL’s meshing and remeshing manual](https://doc.cgal.org/latest/PMP_Remeshing/).

The nine-face top flap contained a three-face junction internally. It reduced to its attachment in 13 elementary collapses that fixed the entire surviving complex. Across 2,140 samples its carrier lay within 1.05% of the diagonal in position and 0.78% in medial radius. Removal alone left the top carrier path at 2.19%. Relaxing and removing the flap produced 464 faces. All eight outputs retained Betti numbers (1, 1, 0) and had zero detected crossings. In the broad view 98.64% of the previous opening stayed clear in the full 1.5% trial and 98.19% in the full 3% trial. A larger proposed motion at the left spike produced a local embedding failure, so the accepted 3% solution retains a visible zigzag there. These results apply to the marked paths on one hip. [Measurements and collapse sequence](../../benchmarks/phase3-1/seam-relax.json) · [Meshes, control weights and source mappings](../../benchmarks/phase3-1/seam-relax.zip)

The same environment as the replay instructions below runs this study from the repository root. The publisher compares both complete runs byte for byte.

```powershell
foreach ($side in @('verified','replay-verified')) {
    & $py "$src/seam_study.py" "$w/seams/$side"
}
& $py "$src/seam_publish.py" "$w/seams"
```

### Single-rim bump reduction

The default treatment follows a stretch of rim through a departure from its local direction and back again. Its **height** is the greatest 3D distance from the stretch to the segment between its shoulders. The same original shoulders define the measurement for the fitted sheet, the earlier rounded sheet and the bump treatment. [Inspect a hip notch](../../docs/detail-cleanup.html?specimen=pelvis&corner=bumps&detail=b8&pose=profile) · [Inspect a scapular bulge](../../docs/detail-cleanup.html?specimen=scapula&corner=bumps&detail=b8&pose=profile)

| Bone | Measured stretches | Mean height as fitted | After tip rounding | After bump reduction | Original stretches below 0.25% | Freshly detected stretches | Faces |
|---|---:|---:|---:|---:|---:|---:|---:|
| Scapula | 11 | 1.15% | 1.01% | 0.65% | 6 of 11 | 4 | 468 |
| Hip | 10 | 1.77% | 1.26% | 0.91% | 3 of 10 | 5 | 473 |

![The same inward notch on the hip and outward bulge on the scapula, before and after fitting the entire stretch.](../../benchmarks/phase3-1/bump-fit.png)

Lengths use the bone diagonal. The detector considers shoulder spacings of 0.5–13%, follows less than 18% of arc, requires at least 4% excess length over the chord and at least 0.25% excursion height. The flanks on either side must support the direction between the shoulders. Competing stretches with overlapping interiors are ranked by excess length. Scanning the edited sheet afresh can produce different shoulder pairs. The matched-height and fresh-detection columns answer different questions.

The algorithm pulls intermediate editable controls toward the chord in 3D. It compares two ways to place them along that chord, using original arc fractions or monotone projected positions. The same rule handles both signs of a zigzag. Existing control weights carry every affected mesh vertex. Partial moves must stay within the cumulative 1.5% position allowance, preserve face orientation, retain at least 10% of each triangle’s previous oriented area and pass the crossing check. The treatment keeps its two shoulders fixed and skips a span whose interior contains a branch attachment or point contact. The underlying idea of generalizing a small bend by its baseline also appears in Wang–Müller cartographic simplification. The lab uses its own flanking-direction test and checks on shared 3D sheets. [Esri’s explanation of the Wang–Müller method](https://pro.arcgis.com/en/pro-app/3.6/tool-reference/cartography/how-simplify-line-works.htm)

Of the 21 measured stretches, 14 projected outward relative to the adjoining sheet, two inward, and five had an ambiguous side. All qualifying stretches were open rims on these specimens. The tests included junction paths, but these data establish no junction improvement. The 3.44% scapular bulge still measures 3.16%. A hip bulge at a shared attachment measures 2.38% in the fitted and targeted sheets and 1.78% in the rounded comparison. Each candidate retained its editable control count, medial radii and mesh connectivity. Both had zero detected triangle crossings. Missing original projected area in edge-on view A changed from 20.72% to 21.24% on the scapula and from 15.04% to 15.34% on the hip. Independent runs reproduced both meshes, their editing weights and all measurements. [Every measured stretch](../../benchmarks/phase3-1/bump-fit.json) · [Medial meshes and control weights](../../benchmarks/phase3-1/bump-fit.zip)

## Rounding the sharp turns that survive the fit

The atlas now opens at 8% island diameter, 1.5% curve deviation and **Allow larger changes**. On those sheets, open rims accounted for 47 of the 52 sharp turns on the scapula and 38 of 43 on the hip. We compared moving existing curve controls, rounding individual corners with a quadratic Bézier segment, and doing both. All treatments act on the sheet geometry. [Inspect a reduced scapular bend](../../docs/detail-cleanup.html?specimen=scapula&corner=rounded&detail=improved) · [Inspect a remaining hip bend](../../docs/detail-cleanup.html?specimen=pelvis&corner=rounded&detail=remaining)

| Bone | Corner treatment | Faces | Turns >45° | Turns >90° | Sharp length | Edge-on A area missing |
|---|---|---:|---:|---:|---:|---:|
| Scapula | As fitted | 468 | 52 | 17 | 6.42% | 20.72% |
| Scapula | Relax sharp controls | 468 | 18 | 6 | 2.55% | 22.28% |
| Scapula | Round tips only | 626 | 15 | 7 | 4.87% | 20.97% |
| Scapula | Relax and round tips | 522 | 11 | 3 | 2.05% | 22.38% |
| Hip | As fitted | 473 | 43 | 19 | 7.07% | 15.04% |
| Hip | Relax sharp controls | 473 | 27 | 7 | 3.15% | 18.00% |
| Hip | Round tips only | 635 | 16 | 6 | 5.70% | 15.43% |
| Hip | Relax and round tips | 505 | 21 | 5 | 2.94% | 18.11% |

The angle is the 3D change of direction between consecutive segments. All rows follow the same paths of at least 4% of the bone diagonal. The sharp-length column measures the fraction of the sampled path bending more than 45°, using points 1% of the diagonal on either side. This second measure lets us compare curves with different numbers of segments. The final column measures missing projected area against the original MATTopo sheet in the same edge-on view.

![Rim close-ups from the interactive comparison. The marked scapular turn changes from 162° to 26° and the hip turn from 87° to 18°.](../../benchmarks/phase3-1/turn-fit.png)

Relaxation moves existing two-valent controls toward their neighbours along the traced curves. Shared branch attachments and point contacts stay pinned. Candidate steps are shortened where they would invert or intersect a face, exceed the fit allowance, or worsen a control-chain turn beyond 90°. The local rounding pass trims each eligible corner and samples a quadratic Bézier curve through the trimmed span. All incident sheets use the same new edge samples. The minimum tested trim is 0.15% of the bone diagonal. Position and medial radius share a cumulative 1.5% limit relative to corresponding points on the sheet immediately after island removal. [Farin, B-Spline Curves](https://www.cs.cmu.edu/afs/cs/academic/class/15456-f15/Handouts/CAGD-chapter8.pdf)

On the hip, rounding tips alone gave the fewest turns over 45°. Relaxing first used 130 fewer faces and gave the lowest sharp length. In the combined result, one hip hairpin still turns 130° because the tested roundings exceeded the position allowance. A scapular bend at a shared attachment went from 78° to 82° as the neighbouring controls moved. The hip still has a separate four-edge group. Rounding adds no editable controls and removes no additional islands. Each of the eight results reproduced byte for byte, retained the input homology and had zero detected triangle crossings. [Measurements](../../benchmarks/phase3-1/turn-fit.json) · [Geometry, control weights and corner-level decisions](../../benchmarks/phase3-1/turn-fit.zip)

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

To reproduce just the corner comparison, use the environment and variables above with the committed island-study archive. The publisher checks both runs and writes the new ZIP, measurements and updated interactive comparison.

```powershell
foreach ($run in @('verified','replay-verified')) {
    foreach ($bone in @('scapula','pelvis')) {
        & $py "$src/turn_run.py" "$w/$run" $bone
    }
}
& $py "$src/turn_publish.py" $w
```

For the inward and outward bump experiment, run the following using the same environment. The published corner and island archives supply its comparison sheets.

```powershell
foreach ($run in @('verified','replay-verified')) {
    foreach ($bone in @('scapula','pelvis')) {
        & $py "$src/bump_run.py" "$w/bumps/$run" $bone
    }
}
& $py "$src/bump_publish.py" "$w/bumps"
```
