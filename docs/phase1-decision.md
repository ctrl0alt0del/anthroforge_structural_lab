# Phase 1 decision — raw structural extraction

[Open the interactive Phase 1 atlas](phase1-report.html) to compare the meshes, reconstructions and individual run records in a browser.

**Carry MATTopo’s mixed-dimensional medial mesh into Phase 2 as the primary research candidate.** On the common configuration it produced connected, correctly looped, thinned meshes on seven of eight specimens. Each met the pre-existing fine surface-error threshold. The eighth specimen, the scapula, produced a usable raw mesh but failed during thinning. A second tetrahedralization of the same boundary yielded a thinned scapula with the expected topology and a volumetric IoU of 0.964. Tetrahedralization sensitivity is a qualification condition for this method.

A subsequent repair completed thinning on the original scapula tetrahedralization. The repaired sheet has 2,378 vertices and the expected topology. The table below describes the original comparison. [Verified repair and archive recovery](#repair-and-verification-on-the-original-scapula)

The initial benchmark contains four anatomical specimens and four synthetic controls. The [experiment matrix](../benchmarks/phase1-matrix.csv) gives all 48 experiment–specimen dispositions. The [measurement table](../benchmarks/phase1-comparison/summary.csv) covers 26 historical results, 32 matched-site controls and 48 upstream stage outputs or dispositions. Two ring replay and two scapula sensitivity records are reported separately. Source hashes, raw geometry, failure logs, diagrams and reproduction commands accompany the results. [Evidence archives](../benchmarks/phase1-comparison/archives) · [Reproduction guide](../experiments/phase1/README.md)

A follow-up uses the same CGAL graphs to loft measured source profiles. The dense loft improved the rib from 46.1% to 91.7% overlap. On the scapula it reached 66.2% with 1,268 intersecting triangle pairs. [CGAL loft experiment](cgal-guided-loft.md)

## Comparison on the eight baseline surfaces

“Topology” means the expected Betti numbers of the exported, abstract medial vertex–edge–face complex over Z₂. “Surface” means the Phase 0 medium bidirectional surface P95 threshold. “Both” requires both on the same specimen. Missing or rejected outputs count against eight. IoU medians use the available volume measurements. [Per-run measurements and thresholds](../benchmarks/phase1-comparison/summary.csv)

| Method | Topology | Surface | Both | Median IoU | Interpretation |
|---|---:|---:|---:|---:|---|
| cMCF plus graph contraction | 8/8 | 0/8 | 0/8 | 0.146 | Retains graph topology while losing much of the shape. |
| Official CGAL graph (E01) | 8/8 | 2/8 | 2/8 | 0.424 | Useful curve comparator. The ring and branching tube pass both checks. |
| Interior sampled Voronoi (E03) | 3/8 | 7/8 | 3/8 | 0.974 | Strong raw geometric coverage with high complexity and spurious cycles. |
| MATTopo after thinning (E04) | 7/8 | 7/8 | 7/8 | 0.980 | Preserves the ring and pelvic openings. Common-input scapula thinning fails. |
| Q-MAT after simplification (E05) | 4/8 | 5/8 | 4/8 | 0.923 | Compact on simple cases. Scapula retains 33 false cycles. One branch centre escaped the entire source domain. |
| MATFP after thinning (E06) | 2/8 | 6/8 | 1/8 | 0.979 | Retains much of the thin scapular geometry, but its medial mesh splits into eight components. The branching tube passes both checks. |

E02 used CGAL’s actual contraction steps and complete input-vertex mappings. Of 70 saved stages, at least one meets the opposing-surface screen on the rib, curved tube, branch and ring. All stages fail the screen on the femur, scapula, pelvis and bent plate. That screen requires retained extent ≥80%, thin-pair median separation ≤20% of its initial value and ≤5% outside midpoints. CGAL reconstructs only 19.4% IoU on the scapula and 9.5% on the pelvis under the measured nearest-boundary radii. [CGAL stage archives](../benchmarks/phase1-comparison/archives)

E05 used the available 2015 Q-MAT simplifier on the preserved E03 input with a target of half the input vertices, capped at 200. Its branching-tube result contains a centre roughly 1.43 million input diagonals from the origin. The geometry and homology are retained, and the volume evaluator records why that domain exceeded its grid limit. Q-MAT+ is a separate 2019 algorithm. No verified Q-MAT+ executable or source was identified in the consulted releases, so its performance is unmeasured. [Q-MAT implementation](https://github.com/ningnawang/QMAT) · [Q-MAT+ paper](https://doi.org/10.1016/j.cagd.2019.04.007)

## MATTopo by specimen

P95 uses the input’s normalized coordinate units, with the original input bounding-box diagonal equal to one. The chord column is the 95th percentile absolute relative error of occupied chord lengths along three PCA axes. A value of 0.33 means a third of the reference chord length. Values below use the finer grid. [Common configuration](../benchmarks/phase1-comparison/official) · [Scapula sensitivity run](../benchmarks/phase1-comparison/sensitivity)

| Specimen and stage | Medial vertices | IoU | Surface P95 | Chord error P95 |
|---|---:|---:|---:|---:|
| Rib, thinned | 2,327 | 0.979 | 0.0016 | 0.167 |
| Femur, thinned | 2,219 | 0.980 | 0.0019 | 0.200 |
| Scapula, primary raw | 2,377 | 0.963 | 0.0021 | 0.333 |
| Scapula, alternative thinned | 2,375 | 0.964 | 0.0020 | 0.333 |
| Pelvis, thinned | 2,187 | 0.973 | 0.0022 | 0.222 |
| Curved tube, thinned | 1,312 | 0.987 | 0.0018 | 0.115 |
| Bent plate, thinned | 2,330 | 0.978 | 0.0022 | 0.111 |
| Branch, thinned | 1,290 | 0.984 | 0.0020 | 0.100 |
| Ring, thinned | 1,696 | 0.993 | 0.0018 | 0.053 |

The primary tetrahedralization preserved all surface vertices and boundary triangles and used 407,385 tetrahedra on the scapula. Full-array GPU transfers exhausted memory. Batched transfers completed raw extraction and exported both the clean medial geometry and the version containing tetrahedra and multiplicities. The upstream internal topology check reported a pass, then thinning terminated before producing a mesh. On the same input boundary, TetGen’s boundary-preserving configuration without the quality option used 190,123 tetrahedra and completed thinning at the same sphere budget and threshold. The batched and full-array ring results have identical aligned SHA-256 hashes at both stages. [Failure record](../benchmarks/phase1-comparison/failures.json) · [Ring replay](../benchmarks/phase1-comparison/repeat)

### Why the primary scapula thinning stopped

The extractor lost a short connection inside input tetrahedron 259443. The restricted power edge where medial sites 1707, 1708 and 1709 meet crosses six tetrahedra in sequence. The recorded diagram assigns the first four to one connected piece and the last to a second piece. All three sites have a cell in the intervening tetrahedron, but none records the shared edge there. The medial mesh generator assigns one face per site triple and uses the number of pieces as its multiplicity. As a result, face 5918 has multiplicity two while all three of its edges have multiplicity one. IDs here are zero-based and refer to the primary run. [Raw exports](../benchmarks/phase1-comparison/archives/mattopo-scapula.zip) · [Face generation](https://github.com/ningnawang/libmat/blob/7f3097a37aed9a09e21dc601934dd4f47178c604/src/matbase/medial_mesh.cxx#L486)

The preceding topology check runs cell and facet checks and omits the available edge-component check. During thinning, libmat expects a face of multiplicity greater than one to have a matching edge. The pairing map was empty. While processing medial tetrahedron 1437, the lookup for face 5918 threw an uncaught `std::out_of_range`. The full debugger rerun produced a byte-identical raw export and the same failure. Replaying the archived raw mesh directly through CPU thinning also threw `map::at`. Replaying the alternative archive finished with 2,375 vertices, 7,178 edges and 4,804 faces. [Topology checks](https://github.com/ningnawang/libmat/blob/7f3097a37aed9a09e21dc601934dd4f47178c604/src/matfun_fix/fix_topo.cxx#L450) · [Failing lookup](https://github.com/ningnawang/libmat/blob/7f3097a37aed9a09e21dc601934dd4f47178c604/src/matfun/thinning.cxx#L134)

An instrumented full run logged the input tetrahedron IDs for each of the three sites and reproduced the original raw SHA-256. An independent check used the program's float input coordinates and squared radii, then exact rational arithmetic for the intersection of two equal-power planes and its clipping against the tetrahedra. The missing interval is approximately 0.0000496 units long in MATTopo's 1,000-unit working frame. It joins its neighbors at both ends and the three sites attain minimum power there. This establishes the lost incidence. [Recorded IDs, hashes and stack](../benchmarks/phase1-comparison/failures.json)

### Repair and verification on the original scapula

The loss occurs when the CUDA clipper constructs a tetrahedron face plane. In `tri2plane`, `plane_from_point_and_normal` stores the offset `-dot(P, n)` in single precision using global coordinates. For sphere 1707 in tetrahedron 259443, the next bisector (sphere 1709) tests a vertex formed by tetrahedron faces 3 and 0 and the bisector with sphere 1708. The rounded offset flips the sign of that decision. The double-precision determinant downstream receives the already rounded plane. [Original face-plane code](https://github.com/ningnawang/libmat/blob/7f3097a37aed9a09e21dc601934dd4f47178c604/include/common_cuda.h#L244) · [GPU regression fixture](../experiments/phase1/test_power_clip.cu)

The historical decision had determinant −10.5505. The decisive error was on local face 0, with input vertices 50723, 83890 and 50544. Its stored offset was -86808.6484375. Re-evaluating that offset with the same normal and face vertex in double precision gave -86808.64042340522. Correcting only face 0 changed the determinant to +6.3796 and recovered both endpoints in all six bridge checks. Correcting any other face individually recovered none. Upgrading the bisectors alone left the sign negative. The repair constructs the tetrahedron faces and weighted bisectors in double precision relative to the current sphere. With the failing sphere set held fixed, the GPU retained both segment endpoints for all three spheres, in both clipping orders. The twelve checks in the two neighboring tetrahedra also retained both endpoints. [Patch](../experiments/phase1/patches/libmat-power-clip.patch) · [Measurements](../benchmarks/mattopo-power-clip/results.json)

| End-to-end run on the original quality tetrahedra | Thinned vertices | Edges | Faces | Components, tunnels, cavities |
|---|---:|---:|---:|---|
| Scapula | 2,378 | 7,208 | 4,831 | 1, 0, 0 |
| Femur | 2,221 | 7,377 | 5,157 | 1, 0, 0 |
| Ring | 1,696 | 5,341 | 3,645 | 1, 1, 0 |

The scapula input was byte-identical to the failed run (407,385 tetrahedra). With 2,048 starting spheres and thinning threshold 0.1, the complete run took 2 min 58 s. Two builds produced byte-identical raw and thinned scapula exports. In the adaptive rerun, sphere 2379 attained lower power throughout the old interval, so the final raw complex no longer contains face (1707, 1708, 1709). The fixed-site test above is the direct check on the missing segment. These runs verify thinning and abstract topology on three inputs. [Scapula evidence](../benchmarks/mattopo-power-clip/scapula.zip) · [Femur](../benchmarks/mattopo-power-clip/femur.zip) · [Ring](../benchmarks/mattopo-power-clip/ring.zip)

**Recovery of the archived raw result.** The exact six-tetrahedron chain establishes one connected component for the original triple. On a copy of the failed raw archive, changing only face 5918’s multiplicity from two to one let the original CPU thinner finish at 0.1 with the stored face importances. That yielded 2,372 vertices, 7,250 edges, 4,879 faces and Betti numbers (1, 0, 0). The unchanged archive reproduced the exception. As a control, the same CPU replay reproduced the alternative-tetrahedralization output byte for byte. This recovery depends on the independently verified connection for this face. The archive includes both aligned scapula results in distinct directories. [Evidence and hashes](../benchmarks/mattopo-power-clip/results.json)

## What the measurements establish

- **Site controls.** Each specimen used the same exact reference triangles at 1,024 and 2,048 sites, with either area-proportional sampling or equal probability per face. Area sampling raised median IoU from 0.924 to 0.963 as the budget doubled. Equal-face sampling rose from 0.882 to 0.937. Correct abstract topology changed from 5/8 to 4/8 under area sampling and from 4/8 to 5/8 under equal-face sampling. Increasing site density improves reconstruction on this set without guaranteeing topology. [Matched-site results](../benchmarks/phase1-comparison/sampling)
- **Reconstruction.** The evaluator rasterizes the union of linearly interpolated spheres over every medial vertex, free edge and triangle. The reference mesh and reconstruction share a lattice anchored to the source in its PCA frame. At 144 and 216 samples per PCA bounding-box diagonal, maximum absolute IoU change across measurable primary and historical cases was below 0.008. Surface distances use 4,096 area-sampled points in each direction to the opposing triangulated surface. A missing chord midpoint incurs unit relative error. Local chord error remains substantial in thin areas despite small global surface distances. [Evaluator](../tools/phase1_fidelity.py)
- **Topology and openings.** The target solid has one tunnel in the ring and pelvis and none elsewhere. The processed MATTopo projections cover 99.7% and 100% of their respective reference openings. This overlap measures the location of the largest projected aperture. The evaluator also reports solid components, tunnels and cavities on the occupied grid, alongside the voxelized reference. At the finer grid the input bent plate itself acquires an artificial tunnel. Grid topology and projection overlap have limited resolution. Raw pre-thinning exports can contain boundaries of filled tetrahedra. Their 2-complex Betti counts describe the serialized faces and cannot certify the complete 3-complex. [Raw and processed records](../benchmarks/phase1-comparison/official)
- **Visual checks.** In a shared view, CGAL traces the rib axis but loses the sheet of the scapula. Q-MAT leaves gaps across the scapular blade. MATFP and raw MATTopo retain a sheet across that blade, while MATFP loses the middle of the curved-tube control. MATTopo’s dense mesh on the shaft and ring also demonstrates the remaining simplification problem. These views show medial centres, edges and faces. [Anatomical comparison](../benchmarks/phase1-comparison/anatomy.png) · [Synthetic controls](../benchmarks/phase1-comparison/controls.png)

Phase 1 closes the initial extraction comparison. Phase 2 can use the saved raw complexes to test which features can be removed while retaining topology, local thickness and significant openings. The atlas contains one specimen per anatomical class. Population generalization, full perturbation stability, exact local thickness and editable SCP fitting remain later research questions.
