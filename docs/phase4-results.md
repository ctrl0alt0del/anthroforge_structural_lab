# Phase 4 · Intrinsic coordinates and local edits

The rib supports a working one-path edit. Its longest CGAL tree path retained 99.65% of its assigned source area in the correspondence test. All 34 sections were valid, and the assembled loft had zero detected intersecting triangle pairs before and after a local width increase. A synthetic bent plate supported a middle sheet, thickness and a local bend. The whole scapula still failed as an editable sheet. [Live coordinate atlas](http://127.0.0.1:63371/phase4.html) · [Offline atlas](phase4-results.html) · [Protocol and replay](../experiments/phase4/README.md)

![Measured rib path and cross-sections, bent-plate middle sheet and scapular middle charts in their source silhouettes.](../benchmarks/phase4/guides.png)

## What was run

All ten classified specimens contributed their 15 connected regions. Phase 4 froze the settled area-weighted E17 dimension in each native CGAL patch, then joined adjacent faces with equal dimensions. This retained the whole-scapula sheet label, the separate bulb and stem, and the femur's missing compact head. Bone names entered the report and the control comparisons only. The primary experiment compared coordinates on two rigid poses of each input. Two full independent runs and the separate longest-path comparison reproduced. [Verification](../benchmarks/phase4/verification.json) · [Per-region results](../benchmarks/phase4/regions.csv)

| Specimen | Coordinate result | What the edit established |
|---|---|---|
| Rib | All three branch lofts together produced 848 intersecting pairs. The single longest path kept 193 of 196 graph edges and 99.65% source coverage. | 34 stations. The 10% local width edit on the longest path passed with zero detected crossings. |
| Branching tube | The five extracted paths had valid sections individually at all 45 requested stations. Their separately capped lofts intersected. The longest tree path covered only 68.7% of the assigned surface. | A one-path reduction can discard a real arm. Neither policy produced a qualified junction. |
| Curved tube | One continuous path, 32 valid sections. | Baseline and widened sweep passed. |
| Ring | One periodic path, 80 sections. The reference-to-path and path-to-reference P95 distances both measured about 0.051% of the specimen diagonal. The Reeb graph retained one cycle. | The transported frame closed at the seam to numerical precision and the width edit retained a crossing-free sweep. |
| Femur | The main 1D region covered 81.8% of the bone. Four paths yielded 35 stations, with ten recorded faults. The assembled loft had 461 intersecting pairs. Each of the three smaller sheet regions failed its screen. | Intrinsic coordinates along the shaft do not establish a joined shaft–head primitive. The settled labels supplied no compact head region. |
| Bent plate | One recovered chart held 95.6% of the candidate facing skin. The tested middle surface had no sampled exterior points. All three UV solvers had zero detected folds or planar overlaps. | Bend plus thickness edit passed all three screens. Sampled P95 distance was 0.69% of the specimen diagonal from recovered sheet to known sheet, and 1.16% in reverse. |
| Scapula | 560 disk charts, 77.8% candidate facing coverage. The uniform circular map had zero local flips and zero within-chart UV overlaps. The reassembled 3D middle surface had 5,810 intersecting triangle pairs. | An individually unfolded chart can still occupy the same physical space as another part of the sheet. A whole-scapula thickness/bend edit failed. |
| Hip bone | The dominant sheet retained 69.5% of its candidate facing skin. The middle surface had 710 intersecting pairs. The small 1D region owned no complete graph edge. | Neither region qualified. No artificial segment was added across the opening. |
| Sphere | A stable centre and three tied principal variances. | The size edit passed. Rotation of individual principal axes is undetermined. |
| Bulb and stem | The bulb's centre and size edit passed. Its two transverse axes were ambiguous. The stem used the supplied analytic guide; one of its 15 sections crossed the classified region boundary. | The compact edit is regional. The bulb–stem interface still needs joint treatment. |

Five of the 15 primary region screens passed. The alternate path also passed for the anatomical rib. This count describes coordinates and the particular test edits. The benchmark has one example of each anatomical bone, and does not establish generality across patients or remeshing. The cross-branch test includes contacts between separately built branch meshes, which the earlier Phase 1 loft report excluded. Source correspondence coverage measures the area associated with retained graph nodes and is distinct from volumetric IoU. [Longest-tree-path matrix](../benchmarks/phase4/tree-paths.csv) · [Full results with pose errors and per-path faults](../benchmarks/phase4/results.json)

## What failed on the scapula

The difficulty already exists before the sheet receives UV coordinates. The classifier assigned the whole bone to one sheet. Phase 4 selected a facing skin and paired inward rays with opposing walls. Folding and nearby structures allow individually valid pairs to disagree about the same physical middle. Every sampled midpoint, face centre and edge midpoint on the final middle charts was inside the original solid, yet the assembled triangles crossed. The test establishes that 3D intersections exist. The anatomical identity of each mismatched wall pair has not been independently annotated. [Inspect the scapula charts](http://127.0.0.1:63371/phase4.html?specimen=scapula)

| Sheet method | Bent plate | Scapula |
|---|---|---|
| Uniform weights, circular boundary | No fold or overlap. Physical edit passed. | Zero local folds and zero within-chart UV overlaps across 560 charts. The 3D sheet failed. |
| Cotangent harmonic, circular boundary | No fold or overlap. Physical edit passed. | 153 flipped or collapsed triangles and 1,069 within-chart intersecting pairs. |
| Laplace–Beltrami eigenfunctions | No fold or overlap. Physical edit passed. | 196 tiny charts had too few vertices for the required solve. On the other charts, 5,137 triangles flipped. |

The same three solvers also unfolded the known generating sheet for the bent-plate control. In the initial centroid-offset construction the recovered bent plate had 48 exterior sample points. Pairing the three individual corners and retreating within a face when an edge ray had no qualifying hit reduced that to zero on the control. The paired-corner rule was then applied to every specimen and both rigid poses. [Sheet-method matrix](../benchmarks/phase4/sheet-methods.csv) · [Known-sheet calibration](../benchmarks/phase4/verification.json)

## Can patch boundaries help simplification?

Current Phase 2 assigns the scapula one connected 2D region. Its twelve underlying CGAL patches still provide candidate boundaries for current Phase 3. We repeated the Phase 4 opposing-wall step on the identical original mesh and the same 54,169 candidate faces. The sole change was whether the hit face had to belong to the starting face’s CGAL patch.

| Permitted opposite wall | Paired source triangles | Candidate facing area covered | Intersecting middle-sheet triangle pairs |
|---|---:|---:|---:|
| Anywhere in the 2D region | 31,847 | 77.8% | 5,810 |
| Within the same CGAL patch | 28,386 | 71.7% | 5,337 |

The editor’s extended acromion selection crosses four native patches while remaining inside the single 2D region. The boundary restriction lost 6.1 percentage points of facing coverage. Some removed pairs may have been valid. Thousands of crossings persisted. Both cases miss the sheet screen of at least 80% coverage and zero middle-sheet crossings. This comparison held the physical bone fixed and ended before UV fitting. To test actual simplification, isolate an attachment, retain the process separately or suppress it at the chosen abstraction level, and rerun the same Phase 4 solver with a record of retained and removed source area. [Replay the paired check](../experiments/region_guidance/scapula.py)

## Use the results

The live and offline atlas use the measured coordinates. Select a specimen, region, and path or sheet chart. On a curve, move the station control to read its contour, width, height and angle relative to its transported frame. On a sheet, click the UV view to locate the same vertex on the 3D middle surface and read its thickness. The bend and thickness controls replay the tested displacement fields. The atlas includes failed geometry for inspection. The full-precision archive includes source correspondence, seams, frames, UV coordinates, principal bending directions and editable fields. [Coordinate archive](../benchmarks/phase4/coordinates.zip) · [Versions](../benchmarks/phase4/versions.json) · [Provenance](../benchmarks/phase4/provenance.json)

Phase 4's whole-inventory acceptance remains unmet. The tested rib path and the synthetic control charts are candidates for subsequent fitting experiments. Reliable junctions, overlapping sheet supports and region interfaces remain open. Anatomical reference geometry derives from BodyParts3D, © The Database Center for Life Science, CC BY 4.0. [Source attribution](../inventory/ATTRIBUTION.md)
