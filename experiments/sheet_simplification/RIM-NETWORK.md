# Phase 3.1 · Rebuilding a sheet from its rims and junctions

The [5% follow-up](DETAIL-CLEANUP.md) compares physical island removal, curve fitting and their combined effect, with direct coverage measurements against this study’s 5% meshes.

This experiment tests whether the detected curve network can serve as a simpler scaffold for the original MATTopo sheet. The scapula and hip use identical settings. The original and the previous 2% enclosing collapse remain available in the viewer. [Interactive results](../../docs/rim-network.html) · [Measurements](../../benchmarks/phase3-1/rim-network.json) · [Curves, patch assignments and meshes](../../benchmarks/phase3-1/rim-network.zip)

## What the scattered marks represent

![Original scapula beside the 853-face reconstruction, with shared rims and junctions above and the corresponding triangles below](../../benchmarks/phase3-1/rim-network-scapula.png)

Orange edges have one incident face. Teal edges have at least three. A component that looks isolated when displaying only those edges can be attached to the rest of the sheet through ordinary faces. Of 3,176 marked scapula edges, 3,142 belong to a single connected network. The other 34 form eleven groups of at most six edges. The equivalent counts for the hip are 3,425 edges in one network and 40 in twelve small groups.

At the 2% setting the initial local operation removed eight attached scapula side sheets. Two small groups had only open rims and one exceeded the 3D extent limit. Ten hip groups qualified as attached side sheets and two were too long in 3D. The final reconstructed sheets contain four and two small groups. Counts can change during later edits as the topology of the curve network evolves. The viewer can zoom to each original group and report its individual inspection result.

| Cleanup scale | Scapula faces | Hip faces | Maximum sampled 3D error, scapula / hip | Broad-view footprint missing, scapula / hip |
|---|---:|---:|---:|---:|
| 1% | 1,473 | 1,869 | 1.65% / 1.63% | 1.71% / 2.13% |
| 1.5% | 1,039 | 1,320 | 1.93% / 2.83% | 2.09% / 2.62% |
| 2% | 853 | 1,064 | 2.02% / 2.81% | 2.36% / 3.50% |
| 3.5% | 717 | 782 | 2.56% / 3.44% | 2.57% / 3.09% |
| 5% | 641 | 714 | 2.83% / 3.52% | 2.14% / 3.91% |

The previous enclosing collapse gave 1,561 and 2,390 faces at 2%, with full broad-view coverage. At the new 2% setting the scapula and hip lose respectively 10.04% and 9.91% in the first edge-on view and 4.03% and 7.86% in the other. The earlier enclosing procedure gives better silhouette coverage. Each of the ten curve-based candidates had zero detected triangle crossings and matched the source mod-2 Betti numbers. The study provides no anatomical verification of individual branch identity.

## How the reconstruction works

1. **Inspect small curve groups as 3D geometry.** A page eligible for deletion is a bounded, connected manifold patch with disk Euler characteristic attached to the rest along a tree or a single point. Its sampled positions and radii must be supported by the remaining faces. A second option fits a fan when an interior neighborhood has one ordinary attachment loop and the original local topology supports filling. Crossing and distance checks constrain replacement. Pure open rims are retained unless they bound a removable attached page. The audit records which operation actually succeeded.
2. **Remove supported side sheets and coarsen the network.** Pair incident faces that continue across the same edge in roughly opposite radial directions. Prefer larger areas as carriers and peel small exposed faces with sampled distance and radius support. Contract eligible edges on the actual singular network. The embedding and link checks apply to the full 3D complex. If a batch introduces crossings, split it and retry the valid edits independently.
3. **Fair long paths.** Trace open rims and junctions separately. At a multiway node, use the straightest available continuations within the same edge type. Process paths at least 4% of the bone diagonal in length. Four bounded passes estimate local direction from arc-length samples. Endpoints and vertices receiving competing paths stay fixed, displacement stays within 45% of cleanup scale, and the deformed faces are checked for flips and crossings. At 2%, turns exceeding 45° decreased from 143 to 123 on the same scapula paths and from 215 to 183 on the same hip paths. The fairing changes coordinates. It does not itself reduce face count.
4. **Rebuild patches from shared curves.** Use the original face adjacency to assemble disks and identify which patches share each curve. Simplify the ordered curves in position and radius using chord deviation. Pin branch and point-only contacts and avoid collapsing distinct paths into the same chord. Harmonic disk coordinates give a parameter domain for triangulation. Add interior geometry or radius samples at the worst interpolation errors to recover curvature. General space curves can admit several different fillings. Using the existing incident faces and interior samples supplies choices that a wire outline alone cannot determine. [Research on identifying surface patches in 3D curve networks](https://doi.org/10.1145/2508363.2508423)
5. **Validate the assembled surface.** Check shared-edge incidence, duplicate or flat triangles, intersections and homology. Restore conflicting charts to their source triangulation, including their boundary vertices in adjacent charts. Finally simplify the interiors while holding every accepted native rim and junction edge fixed. At 2%, 89 of 182 scapula charts and 135 of 282 hip charts needed their source triangulation during fitting. This mixed strategy avoids accepting a visually cleaner wire drawing with a broken surface.

## Reading and reproducing the output

The ZIP has one folder per specimen and normalized cleanup scale. `trim.ma` is the supported-face cleanup. `angular.ma` and `net.ma` have the same connectivity before and after fairing. `fit.ma` is the assembled patch fit. `sheet.ma` is the reduced final mesh. `curves.json` contains shared 3D controls and radii, ordered paths, incident patch IDs, and boundary loops. A two-patch interface created to parameterize a disk is marked separately from a native rim or junction. `mapping.npz` records patch ownership of the network and patch-fit faces, final vertex references and repaired source triangles. The inspector’s small-group coordinates reference the indicated stage.

All distance and radius measurements use the archived MATTopo sheet and sample both directions at intervals up to 0.25% of the bone diagonal. Silhouette losses use triangle-union areas in three fixed projections. Smoothness counts compare the same long paths immediately before and after fairing. The cleanup scale determines which edits the algorithm tries. The measured maxima can exceed that scale. The published geometries, intermediate meshes, assignments and scores must match a separate replay before the report is built.

Use the lab Python 3.10 environment, local inventory and Release tools. Install experimental dependencies in a fresh disposable directory and run from the repository root.

```powershell
$w = 'runs/rim-network-reproduction'
$src = 'experiments/sheet_simplification'
$py = '.\.venv\Scripts\python.exe'
uv pip install --python $py --no-deps --target "$w/deps" shapely==2.1.2 libigl==2.6.3
$env:PYTHONPATH = (Resolve-Path "$w/deps").Path
foreach ($run in @('primary','replay')) {
    foreach ($bone in @('scapula','pelvis')) {
        & $py "$src/rim_run.py" "$w/$run" $bone
    }
}
& $py "$src/rim_publish.py" $w
```
