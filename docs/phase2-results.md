# Phase 2 results

**The experiments are complete. The combined simplifier failed the Phase 2 acceptance test.** At half the MATTopo vertex count it retained the long ridge on a controlled plate and kept both measured openings. It also retained most small bumps. Seven of eight baseline specimens exceeded at least one fidelity tolerance. These results leave automatic protrusion rejection open. [Frozen protocol](../experiments/phase2/protocol.json) · [All gate outcomes](../benchmarks/phase2/gates.json)

![Four aligned views of the same scapula showing the source surface, CGAL graph, original MATTopo sheet, and half-size MATTopo sheet](../benchmarks/phase2/scapula-structures.png)

The brown CGAL branches trace paths inside the bone. The green MATTopo triangles form an internal sheet that extends across the blade. All four panels use the same camera and scale. The last panel shows the sheet after E13 merged half of its vertices.

A subsequent pilot tested one centred click to smooth a bump and one stroke to protect a ridge. [Illustrated guided pilot](guided-pilot.md) · [Open the follow-up in the local atlas](http://127.0.0.1:63371/guided-pilot.html)

**The terminal-branch prototype also failed anatomical review.** Its default scapula selection removed scattered patches from the blade margins and processes. Terminal disappearance and 2.59% volume loss did not establish that a coherent protrusion had been identified. [Archived experiment](http://127.0.0.1:63372/terminal-trial) · [Original measurements](../experiments/editor/removal-results.json)

### A single click on the scapular acromion

Four different points on the original acromion selected exactly the same 19,102 triangles with one closed boundary. The selected region contains all 826 sampled vertices near the matching clavicle and none of the 1,280 within 3 mm of the matching humerus. The inferred boundary had 93.5% vertex-set overlap (intersection over union) with a rough, independently specified planar boundary at the spine. The precise proximal extent awaits anatomical review. [Run the example](http://127.0.0.1:63372/?example=acromion) · [Reference measurements](../experiments/editor/acromion-results.json)

![Actual single-click acromion selection in orange on the source scapula at left, with the MATTopo removal preview at right](../experiments/editor/acromion-selection.png)

The validated preview removes 376 of 2,378 medial centres and 12.40% of represented volume. The sampled coracoid tip, glenoid contact, medial spine and inferior blade retained all their measured occupied voxels. One extra display voxel of support at the attachment prevented a small spurious tunnel in the first cut. This is one guided specimen-level result. Phase 2 acceptance remains failed.

### Adjustable boundaries and raised surface details

A +8% surface-distance offset expands the scapula selection from 19,102 to 26,199 triangles. A point toward the root, outside the neutral patch, now selects that same enlarged patch. Its removal passed both topology grids and retained all occupied samples near the four protected landmarks. The offset was chosen for inspection; the full anatomical boundary has not been established. [Try the wider acromion](http://127.0.0.1:63372/?example=acromion)

![Acromion selection extended toward the scapular spine and the corresponding removal preview](../experiments/editor/acromion-extended.png)

The plate ridge has a long attachment along its base and produced no proposal in the original protrusion search. With a 25% relief fit radius and +0.5% boundary offset, four crest clicks selected the same region. All 91 control vertices above 12% of peak added height were selected. The surface edit reduced volume by 89.4% of the known added volume. Ridge edits export as a source-surface OBJ. On the femur control a smaller radius captured most of the added bump, but the cap failed the fold check. [Inspect the small bump](http://127.0.0.1:63372/?example=bump). Phase 2 remains unqualified across bones. [Try the plate ridge](http://127.0.0.1:63372/?example=ridge) · [Full measurements](../experiments/editor/extent-results.json)

![Orange shows the selected ridge along the curved plate. The right view shows the edited source surface.](../experiments/editor/ridge-selection.png)

## What changed on the scapula

The repaired Phase 1 scapula starts with 2,378 medial vertices, 4,831 sheet triangles and 96.26% volume overlap with the reference bone. All five mesh simplifiers reached 1,189 vertices. Keeping vertices that supported more sampled surface area gave **95.69%** overlap. Keeping the vertices with the largest relative radii gave **80.54%**. The combined score gave **94.62%** with 2,681 sheet triangles. Thin parts of this specimen can carry substantial surface area even when their medial balls are small. [Per-setting measurements](../benchmarks/phase2/summary.csv)

![Scapula volume overlap as the vertex count falls, alongside a measured cross-section of the independent smooth and ridged plates](../benchmarks/phase2/geometry.png)

The cross-section shows the upper surfaces of two independently extracted plates at the same longitudinal position. The solid lines trace the reference meshes. The dashed lines trace the solids represented by the reduced MATTopo meshes. A separate test sampled the added material along the whole ridge. This is a synthetic long-ridge control. Anatomical retention of the actual scapular spine, acromion and coracoid remains unmeasured.

## Seven simplification experiments

| Experiment | What it does | What happened |
|---|---|---|
| E07 · Terminal length | Removes free tip-to-junction or tip-to-sheet paths below a fraction of the input diagonal. | At a 10% cutoff there were no eligible paths on any of the eight thinned MATTopo baselines. The same cutoff removed two shape-contributing CGAL femur branches. |
| E08 · Relative radius | Ranks each original sphere by its radius divided by the largest radius in its input. | The half-budget scapula lost 15.72 percentage points of volume overlap. Radius on its own heavily penalized the thin blade. |
| E09 · Surface coverage | Assigns 16,384 seeded, area-weighted source surface samples to their closest sphere boundary and ranks spheres by assigned share. | Highest fine-grid overlap among the five mesh scores on six of eight half-budget MATTopo baselines, including all four anatomical specimens. It retained the controlled ridge and failed to reject the seven informative small bumps. |
| E10 · Scale axis | Grows all medial radii, recomputes maximal balls of the voxelized grown solid, then shrinks the recovered radii. Produces a ball set at each scale. | At scale 1.25, grid 144, six of seven informative small bumps passed. The outer ridge thirds retained only 75.1% and 77.3% of their original positive probes. Scapula overlap fell to 77.31%. |
| E11 · Persistence | Ranks original spheres by center-and-radius agreement with scale axes at factors 1.1, 1.25 and 1.5. | Half-budget scapula overlap was 90.41%. The ridge passed. One of seven informative small bumps passed. |
| E12 · Removal cost | Deletes each original vertex with its incident simplices in turn, retains surviving faces, edges and balls, and scores the signed change in voxel disagreement with the input. | Half-budget scapula overlap was 95.47%. It gave the highest fine-grid overlap among the five mesh scores on the synthetic branch and bent plate. |
| E13 · Combined | Averages percentile ranks for radius, coverage, persistence and removal cost. | All eight MATTopo baselines reached the half budget with the expected abstract topology. Only the ring passed the complete baseline test. No informative small bump passed. |

E08, E09, E11, E12 and E13 use identical edge contractions and size checkpoints. A low-ranked vertex can merge into a higher-ranked neighbor when the simplicial link test passes and surviving triangles keep their orientation. Scores are computed once on the starting complex. Output vertices retain original positions and radii. E07 uses length cutoffs, and E10 has its own scale and spatial resolution. A 50% retention setting halves the number of medial vertices. It has no fixed anatomical meaning. [Contraction algorithm](../tools/phase2_collapse.py) · [Scoring implementation](../tools/phase2_scores.py) · [Original E07 investigation](phase2.md)

![Scapula silhouettes colored by the local discrepancy between the reference solid and every simplification output](../benchmarks/phase2/scapula-methods.png)

The maps look straight through the scapular blade. At each pixel, green means the two solids occupy the same depths. Orange and red show increasing disagreement, including both missing bone and excess material. Relative-radius pruning (E08) shows a band of error along the blade margins. Surface coverage (E09) keeps more of those margins.

All panels use one 216-sample PCA grid. The mesh scores use their half-vertex outputs, E07 uses the 5% length cutoff, and E10 uses its scale-1.25 ball set extracted at resolution 144. Sampling those fixed balls on this common grid gives a separate display measurement from E10’s native-grid result in the table.

## Which shapes survived the half-budget cut

Overlap is intersection volume divided by union volume against the input solid on the finer grid (216 samples per reference diagonal). Baseline acceptance required the size target and abstract topology, plus voxel topology and three fidelity tests at **both** 144 and 216. The allowable increases were one percentage point of volume-overlap loss, 0.5% of the reference diagonal in 95th-percentile surface distance, and five percentage points in 95th-percentile relative thickness error. The thickness measurement uses chords through the shape along its three PCA coordinate axes. [Full metric definitions](../tools/phase1_fidelity.py)

| MATTopo baseline | Vertices before → after | Overlap before → after | Criteria exceeded |
|---|---:|---:|---|
| Bent plate | 2,330 → 1,165 | 97.84% → 97.36% | Voxel topology |
| Branching tube | 1,290 → 645 | 98.42% → 97.84% | Thickness at 144 |
| Curved tube | 1,312 → 656 | 98.70% → 97.55% | Overlap and thickness |
| Femur | 2,221 → 1,111 | 97.94% → 97.05% | Thickness |
| Pelvis | 2,187 → 1,094 | 97.30% → 96.10% | Overlap and thickness |
| Rib | 2,327 → 1,164 | 97.88% → 97.16% | Thickness at 216 |
| Ring | 1,696 → 848 | 99.29% → 99.21% | Passed |
| Scapula | 2,378 → 1,189 | 96.26% → 94.62% | Overlap and thickness |

Both the ring and pelvis kept one tunnel in the abstract complex and in the reconstructed solid on both grids. Their projected openings retained **99.59%** and **99.77%** of the reference opening pixels on the finer grid. The unaltered bent plate itself voxelized with a small tunnel at both resolutions. Its reduced solid had none on the finer grid. This shows the sensitivity of a strict voxel-topology comparison on a thin plate.

![Input and reduced silhouettes of the ring and pelvis with the measured opening marked on each](../benchmarks/phase2/projected-openings.png)

Dark teal marks the reference opening. On each reduced silhouette, red marks reference opening pixels that closed. The viewing axis for each specimen is the one used in its measured opening test.

A separate embedding diagnostic found **12–53 intersecting triangle pairs on every half-budget E13 sheet**, including 16 on the scapula and 53 on the ring. It found zero on each of the eight starting sheets. The local orientation and connectivity checks allow distant triangles to cross. This finding matters for downstream sheet editing even where the fidelity gate passed. The diagnostic uses a floating-point BVH and trims shared boundaries. [Intersection counts and example face IDs](../benchmarks/phase2/embedding.csv)

![A marked location on the reduced scapula, a zoom of two intersecting sheet triangles, and a perpendicular cut showing them crossing](../benchmarks/phase2/sheet-intersection.png)

The red circle locates one of the 16 reported pairs on the reduced scapula. The enlarged green and orange triangles have no common vertex. Purple marks their intersection segment. A cut through its midpoint shows the two faces crossing inside the sheet.

## Small bumps versus a meaningful ridge

Each paired test sampled 4,096 points in material added to the input surface. A positive probe lies outside the base medial solid and inside the variant medial solid at the same coordinate. A small bump passed if at most 20% of those points remained positive after simplification and the center-set displacement stayed within 2% of the reference diagonal at its 95th percentile. We required at least 50% positive contrast before simplification to credit the filter with rejecting a bump.

![Locations of the artificial femur bump and plate ridge, each beside a magnified section through the added material](../benchmarks/phase2/bump-and-ridge.png)

Each red circle marks the center of the cut. The dashed line traces the original surface and the solid line traces the raised surface. Within the added layer, green marks material distinguished by the two reduced representations and tan marks the remainder. The percentages summarize all 4,096 probes across each feature. The cuts use different horizontal and vertical magnifications to make the shallow femur bump visible. The axes give distances in benchmark units.

![Paired positive probes for eight small MATTopo bump variants and one long ridge before and after half-budget simplification](../benchmarks/phase2/perturbations.png)

**MATTopo E13** failed all seven informative small bumps. The fraction still represented ranged from **48.95% on the branching tube to 94.56% on the bent plate**. On the scapula the original extraction distinguished just 39.04% of the bump layer, making that rejection test inconclusive. Large-bump contrasts remained at 77.88–98.66% after simplification across the eight inputs. The long-ridge pair passed with **98.54%** positive probes after simplification, versus **99.41%** before. Among originally distinguished samples, each longitudinal third retained at least **98.67%**. [Per-pair measurements, including reverse contrasts](../benchmarks/phase2/gates.json)

**CGAL** supplied a graph comparison on every input and perturbation. Its original ball-and-edge solids distinguished less than 50% of the small-bump layer on all eight specimens and 19.41% of the independent ridge. Their small final contrasts cannot establish successful rejection by the filter. At half budget the synthetic Y went from four graph tips to three and from 93.70% to 94.35% volume overlap. The rib went from three tips to two. The CGAL measurements here use interpolated nearest-boundary radii. The [separate loft experiment](cgal-guided-loft.md) measures cross-sectional lofts.

## External methods and digital sensitivity

The upstream **Q-MAT** simplifier ran on exactly the same eight MATTopo meshes and half-vertex targets. On the scapula it retained 95.48% volume overlap and produced 16 extra independent closed 2-cycles in the abstract medial complex. Every Q-MAT output acquired additional 2-cycles (3–36). These counts refer to triangles in the medial representation. The reconstructed scapula solid retained its expected voxel topology. **Q-MAT+** is a distinct published method and has no measured implementation in this comparison. [Q-MAT authors’ release](https://binwangthss.github.io/qmat/qmat.html) · [Q-MAT+ paper](https://doi.org/10.1016/j.cagd.2019.04.007)

**Structural MAT** builds its own surface-derived Voronoi structure and maintains correspondences during simplification. Inspection of the pinned authors’ source showed a surface-to-OBJ pathway without an exported radius per output vertex. A same-input, radius-bearing MATTopo comparison would require an adapter. E09 measures a fixed sphere-shell assignment at the original resolution. [Structural MAT paper](https://doi.org/10.1145/3811291) · [Authors’ source at the inspected revision](https://github.com/sssomeone/structural-mat/tree/9eed9d1a89c85569880229f770b2262b82013646)

**Scale-axis digitization matters.** We measured native-grid resolutions 96 and 144 at scales 1, 1.1, 1.25 and 1.5. Scale 1 reproduced the digital input solid. On the scapula at grid 144 and scale 1.25, retaining every maximal grid-centered ball gave 77.31% overlap. Selecting only balls with a positive winning power cell covered exactly the same grown voxels before shrinking and gave 85.62% after shrinking. The latter still introduced two voxel tunnels. These measurements characterize the two digital implementations. [Scale Axis Transform](https://doi.org/10.1145/1833351.1778838) · [Digital power-map documentation](https://www.dgtal.org/doc/2.1/moduleVolumetric.html)

## Evidence and limits

There are **57 input complexes** comprising 16 archived baselines, 32 small/large bump extractions, four independently extracted smooth/ridged plate inputs, and five patched-MATTopo baseline re-extractions to match the extractor used on their bump variants. The global baseline sweep preserves the Phase 1 archive lineage. Paired tests use matching extractor versions for every contrast. All 57 E13 half-budget meshes reproduced byte-for-byte. Fresh full evaluations of the scapula and ridged plate also reproduced the score vectors, scale axes, derived meshes and metrics. [Reproduction guide](../experiments/phase2/README.md) · [Evidence archives and hashes](../benchmarks/phase2/manifest.json)

The comparison contains **2,174 resolution-specific measurements**, including the Q-MAT and digital power-cell sensitivity runs, and **238 paired feature measurements** across all seven experiments. The Pareto table lists settings on each baseline’s fine-grid frontier when optimizing vertex count, overlap, surface error and thickness error, after requiring matching abstract and voxel topology. Equal measured outcomes at different settings are retained. The intersection diagnostic is reported separately. [Measurements](../benchmarks/phase2/summary.csv) · [Pareto settings](../benchmarks/phase2/pareto.csv) · [Experiment matrix](../benchmarks/phase2-matrix.csv)

One specimen per anatomical class and one controlled long ridge establish a benchmark result. They leave generalization across patients, semantic identification of bone features, and interactive editing latency unresolved. The evidence supports surface coverage and removal cost as comparison baselines for future sheet simplification. The whole-bone vertex budget alone could not distinguish the features to keep from the bumps to discard.
