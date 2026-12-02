# Phase 2 · Dimensional classification

## Current four-bone result

**The patch-voted dimensions and native CGAL candidate boundaries are the final Phase 2 result.** The four-bone Phase 3 experiment uses these fields in the original source-face order. [Phase 3 simplification](structural-simplification.md)

Phase 2 uses the verified Phase 1 CGAL curve graph for the rib and femur, and the thinned MATTopo medial mesh for the hip bone and scapula. E17 estimates local dimension around the selected centres on the original solid. Each native CGAL shape-diameter patch takes the **area-weighted plurality** of its source-face E17 labels. Adjacent patches with the same winning dimension form a connected region. The original patch IDs remain available as candidate boundaries. [Live atlas](http://127.0.0.1:63371/phase2.html?specimen=femur) · [Face labels and region IDs](../benchmarks/dimensional-classification/face-labels.zip)

| Specimen | Phase 1 structure | CGAL patches → final regions | 0D compact | 1D sweep | 2D sheet |
|---|---|---:|---:|---:|---:|
| Rib | CGAL, 197 centres | 4 → 1 | 0% | 100% | 0% |
| Femur | CGAL, 151 centres | 4 → 2 | 10.96% | 89.04% | 0% |
| Right hip bone (pelvis) | MATTopo, 2,187 centres | 3 → 2 | 0% | 0.73% | 99.27% |
| Scapula | MATTopo, 2,378 centres | 12 → 1 | 0% | 0% | 100% |

![Initial dimensions above and final dimensions with native CGAL patch boundaries below, on the four original bones.](../benchmarks/dimensional-classification/anatomical-dimensions.png)

Shares are fractions of original surface area. With CGAL, 32.83% of femoral surface area changed its initial E17 dimension relative to MATTopo and 18.23% changed its final dimension. The new compact region contains the entire exploratory head-cap mask. The prescribed shaft mask lies entirely in the sweep. Patch 3 has a narrow win for sweep (38.05%), ahead of compact (34.10%) and sheet (27.84%). An independently annotated head–neck boundary would be needed to establish its anatomical accuracy. [Patch votes](../benchmarks/dimensional-classification/patches.csv) · [Zone measurements](../benchmarks/dimensional-classification/zones.csv)

All four final face maps were identical between the nominal and finer shifted grid. All four passed the existing broad regional screens. The scapula still receives one sheet label across the blade and processes. No anatomical separation or Phase 4 coordinate edit was tested here. The frozen Phase 4 atlas retains its earlier inputs. [Experiment matrix](../benchmarks/dimensional-classification/metrics.csv) · [Two-run verification, input and software hashes](../benchmarks/dimensional-classification/manifest.json)

## Earlier six-method comparison

**E17, thickness-to-extent ratios, passed six of the eight original benchmark cases. The combined E19 classifier passed three. The original comparison did not qualify an automatic method for the full inventory.** All six experiments ran on four bones, four original synthetic controls and two additional analytic controls. Each started from the reference solid and the original medial structure. The filenames retain the original experiment numbering. [Open the live atlas](http://127.0.0.1:63371/phase2.html) · [Offline atlas](phase3-results.html) · [Run protocol](../experiments/phase3/protocol.json)

## What dimension did a region receive?

On the scapula, the combined method assigns **2D** to its largest connected region. That region covers 71.1% of the surface and is a candidate for a sheet with local thickness. On the rib, the same method assigns **1D** to a connected region covering 99.4%, a candidate for a path with cross-sections. On the sphere control the prediction is **0D**, a compact body around one centre. The dimension describes the proposed guide. The width and thickness of the physical object remain finite.

![The known control generators: a point inside a sphere, a curve inside a tube and a triangulated middle sheet inside a plate.](../benchmarks/phase3/primitive-guides.png)

The atlas outlines each selected connected region and writes its predicted dimension on the geometry. Clicking a visible surface point compares the two methods at that same point. The region menus also list predictions hidden in the current camera view. Region IDs match the downloadable table. Geometric fitting of the predicted guides on real bones remains a later phase. [Inspect the scapula](http://127.0.0.1:63371/phase2.html?specimen=scapula) · [Region dimensions](../benchmarks/phase3/regions.csv)

![Combined dimensional labels projected onto the actual eight baseline surfaces. Purple marks compact, orange sweep and teal plate.](../benchmarks/phase3/classified.png)

A compact region can be described around a point, a sweep extends along a path, and a plate extends over a surface. The colours label the triangles of the unchanged input. Percentages below measure surface area. The experiment did not build fitted primitives.

## Comparison of the six methods

| Method | Decision | Original cases passing | Additional controls passing |
|---|---|---:|---:|
| E14 · Connectivity | Assign the highest incident medial dimension. All eight original MATTopo inputs gave plate everywhere. Repeating on CGAL graphs gave sweep everywhere. | 3/8 | 1/2 |
| E15 · Local volume PCA | Measure how occupied samples spread in three directions within 8% of the diagonal. | 4/8 | 1/2 |
| E16 · Multiscale PCA | Choose the most decisive dimensional score at 4%, 8% or 16% of the diagonal. Small balls of solid can look isotropic even inside a long tube. | 1/8 | 1/2 |
| E17 · Thickness and extent | Compare local long, middle and short spans at the largest radius, using the medial diameter to bound thickness. | **6/8** | 1/2 |
| E18 · Shape Diameter Function | Use official CGAL SDF surface patches. Assign each patch one dimension by averaging E15 evidence over its area. | 4/8 | 1/2 |
| E19 · Combined | Combine connectivity, multiscale PCA, thickness and SDF evidence, then favor agreement between adjacent faces. | 3/8 | 1/2 |

A pass requires the predefined accuracy, continuity, fragmentation, coverage and grid-stability checks on that specimen. Some masks cover only one portion of a bone. E14 can pass a local plate check while assigning plate to the entire bone. E18's native connected patches and their derived dimension labels are both visible in the atlas. [All 60 method–specimen rows](../benchmarks/phase3/metrics.csv) · [Per-region extent, medial diameter and adjacency](../benchmarks/phase3/regions.csv)

## Where E19 succeeded and failed

| Specimen | Expected evaluation region | Correct area | Outcome |
|---|---|---:|---|
| Rib | Whole bone as a sweep | 99.4% | Passed. One connected sweep accounts for 99.4% of the bone. |
| Femur | Middle shaft as a sweep | 99.7% | Shaft screen passed. Only 72.0% of the separate exploratory head-cap mask was compact. |
| Scapula | Inferior body as a plate | 89.0% | Body passed the local check. Across the bone, 33 regions formed and 6.86% of area fell in small regions, above the 5% limit. |
| Hip bone | Upper iliac wing as a plate | 89.8% | Wing passed the local check. Across the bone, 36 regions formed and 5.67% of area fell in small regions. |
| Bent plate | Whole control as a plate | 100% | Passed. One connected plate. |
| Curved tube | Whole control as a sweep | 90.5% | The boundary displacement between grids reached 4.21% of the diagonal, above the 2.5% limit. |
| Branching tube | Three arms as a sweep, evaluated over the whole surface | 18.8% | The largest connected sweep covered 6.6%. Most of the control was labelled compact. |
| Ring | Circular tube as a sweep | 2.4% | The label map reproduced on the second grid but 97.6% of the area was compact. |
| Additional sphere | Compact | 100% | Passed. |
| Additional bulb and stem | Bulb compact, stem sweep, away from the join | 100% bulb, 0% stem | The whole control received one compact label. E17 recovered 100% of the stem and 73.5% of the bulb. |

The analytical controls have known generating types. The bone masks are evaluation proxies fixed in the source atlas frame. They use the middle shaft, inferior scapular body and superior hip-bone wing. Each mask can be displayed on the source geometry. Agreement does not validate exact anatomical boundaries, named processes, all transitions, or performance across patients. [Mask measurements](../benchmarks/phase3/zones.csv)

**Why the ring failed.** PCA at 4% and 8% of the diagonal gave a sweep label to none of the ring's surface. At 16%, it gave that label to the entire ring. Minimum entropy selected the smallest neighborhood for 97.0% of surface area. The resulting compact signal influenced E19. E17 used the larger extent and recovered the circular sweep. On the branching tube the largest PCA scale recovered 71.0% sweep, so changing scale alone still leaves a harder junction case. These observations come from the saved per-scale scores, with the same input and surface correspondence. [Per-centre PCA scores and face assignments](../benchmarks/phase3/face-labels.zip)

**Why the flat bones failed.** E19 identified the predominant plate in both inspected zones, and over 97% of area kept its label on a translated, finer sampling grid. The failures came from small islands across the whole surface. Each island is a connected group of equally labelled surface triangles under 1% of the specimen area. On the scapula, the largest plate region alone covered 71.1% of the entire surface. [Region measurements](../benchmarks/phase3/regions.csv)

## Opposing-wall midpoints and raw MATTopo

For each of the bent plate, scapula and hip bone, 4,096 area-weighted inward rays sampled the original surface. The midpoint was retained if the first hit was a different, sufficiently opposing face. On the bent plate, 86.2% of rays were accepted. With equal point counts, midpoint distance to the known generating sheet at the 95th percentile was **0.32%** of the diagonal, compared with **1.50%** for samples from the unthinned MATTopo triangles. In the reverse direction, the generator-to-sample distances were **1.15%** and **1.23%**. Midpoints improved localization on this plate. Coverage and connectivity still matter for an editable mid-surface. [Mid-surface measurements](../benchmarks/phase3/midsurface.json)

On the scapular body and iliac wing masks, 87.8% and 86.7% of starts had qualifying wall pairs. Their 95th-percentile distances to the raw medial triangles were 0.24% and 0.44% of the specimen diagonal. Without independent anatomical middle surfaces, these comparisons measure agreement. Face pairing is also investigated in published CAD work. This lab used the documented first-hit ray rule. [MidSurfer paper](https://doi.org/10.1016/j.cad.2025.103965)

## Scope and reproducibility

The two complete CPU runs used independent builds and invocations of CGAL 5.4 and the same frozen protocol. The native SDF text matched byte for byte on all ten specimens. The nominal and sensitivity grids, all saved PCA scores and labels, native SDF values, connected SDF segments, and both metric tables reproduced. The sensitivity run changed voxel pitch and grid origin together. The study covers one atlas and does not establish remeshing or cross-patient stability. Phase 4 has no qualified automatic region input from this experiment. [Reproduction instructions](../experiments/phase3/README.md) · [Inputs and hashes](../benchmarks/phase3/manifest.json)

The volume-PCA scores use the square roots of local covariance eigenvalues and minimum-entropy scale selection. CGAL computes per-face shape diameter and segments the surface before the lab maps each patch to a dimension. [Demantké et al.](https://isprs-archives.copernicus.org/articles/XXXVIII-5-W12/97/) · [CGAL 5.4 surface mesh segmentation](https://doc.cgal.org/5.4/Surface_mesh_segmentation/index.html) · [BodyParts3D attribution](../inventory/ATTRIBUTION.md)
