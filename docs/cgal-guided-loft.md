# CGAL-guided cross-section loft

A CGAL curve can drive an editable loft. On the right rib, 34 sections with 32 points per section reached 91.7% volume overlap with the source. The Phase 1 reconstruction from the same graph and its local radii reached 46.1%. The loft also recovered the curved tube and the ring, including the ring opening. The whole scapula and hip bone produced folded branch meshes. Their volume scores describe approximate occupancy and cannot qualify those meshes for use as editable solids. [Explore the measured sections, reconstructions and rib edit](phase1-report.html#loft)

## Results

All eight accepted baseline surfaces received the same four configurations. The table uses 24 longitudinal intervals per input diagonal and 32 polygon points per cut. IoU is intersection volume divided by union volume. Surface P95 is the sampled symmetric 95th-percentile distance in units of the original diagonal. The last column counts intersecting triangle pairs within individual lofts. Intersections between branches are expected at junctions and excluded from this count. [Per-run evidence and editable profiles](../benchmarks/cgal-loft)

| Specimen | Rings | CGAL radii IoU | CGAL loft IoU | MATTopo IoU | Loft surface P95 | Loft chord error P95 | Intersecting pairs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Right rib | 34 | 46.1% | 91.7% | 97.9% | 0.0030 | 100% | 0 |
| Right femur | 30 | 38.8% | 88.7% | 98.0% | 0.0086 | 100% | 5 |
| Right scapula | 94 | 19.4% | 66.2% | 96.4%¹ | 0.0275 | 267% | 1,268 |
| Right hip bone | 36 | 9.5% | 80.2% | 97.3% | 0.0196 | 125% | 569 |
| Curved tube | 30 | 58.9% | 96.4% | 98.7% | 0.0021 | 28.6% | 0 |
| Bent plate | 21 | 0.0% | 92.0% | 97.8% | 0.0114 | 100% | 0 |
| Branch | 40 | 93.7% | 96.5% | 98.4% | 0.0069 | 33.3% | 0 |
| Ring | 42 | 99.0% | 99.1% | 99.3% | 0.0019 | 6.2% | 0 |

¹ MATTopo uses the recorded medial-ball envelope. The scapula primary raw result reached 96.3%, primary thinning failed, and the alternative tetrahedralization produced the 96.4% thinned result. Editable sheet fitting and matched parameter budgets remain untested in this comparison. [Phase 1 decision](phase1-decision.md)

| Intervals per diagonal | 12 points per profile, median IoU | 32 points per profile, median IoU |
|---:|---:|---:|
| 8 | 75.0% | 77.8% |
| 24 | 87.2% | 91.8% |

Increasing station density improved median overlap more than raising the perimeter point count for these four settings. The dense representation uses 672–3,008 sampled 2D control points per specimen, in addition to the graph and station frames. A smaller set of artist-facing controls would require further fitting.

## Geometry and failure cases

- **Rib.** Scaling the two local coordinates of a single middle ring by 1.25 enlarged its cross-sectional area by 56.25%. Replaying the adjacent strips raised occupied whole-rib volume by 1.83%. Scaling by 0.75 reduced occupied volume by 1.55%. The other 33 rings and the guide stayed fixed. At resolution 216 the baseline loft developed one voxel cavity absent at 144. [Measured rib edit](../benchmarks/cgal-loft/rib/edit.json)
- **Scapula.** The dense model used 22 branch lofts. Of 94 stations, 32 planes produced several closed outlines and 13 guide centers lay outside the chosen outline. The fine voxel union had nine components, 143 tunnels and 34 cavities. The reference had one connected solid with no tunnels or cavities. More stations improved overlap across the tested settings while leaving serious surface intersections. A branch-to-surface region assignment and junction construction are plausible experiments. Their benefit remains unmeasured.
- **Hip bone.** The dense loft retained 96.2% of the projected reference opening on the fine grid. It also generated 82 voxel tunnels against one in the reference. Preserving the main opening is compatible with substantial local defects.
- **Controls.** The curved tube and ring reproduced the reference component, tunnel and cavity counts on both grids. The ring retained 99.4% of the projected opening on the fine grid. The branched control acquired one extra tunnel on both grids. The bent plate had nine predicted fine-grid tunnels against one grid-induced reference tunnel. Nineteen of its 21 guide centers lay outside the selected outline.
- **Mesh validity.** All requested cuts yielded a profile. All branch lofts were watertight with consistent face winding across the 32 runs. The femur, hip bone and scapula still had self-intersecting triangles in the dense configuration. Stenciling folded branches defines the reported diagnostic occupancy. The surface P95 and chord metrics also use that occupancy.

## Construction

1. Recover the official Phase 1 CGAL node positions, all edges and input-vertex correspondence. Split the graph into maximal degree-two chains and retain cycles. At leaves, use the largest projection of the mapped vertices along the outward tangent to extend the guide, with a 0.001-diagonal inset. A tangent uses up to 0.04 diagonal of the inward path for this extension. [CGAL skeletonization manual](https://doc.cgal.org/latest/Surface_mesh_skeletonization/index.html)
2. Place stations by arc length. The station plane normal follows a centered guide secant spanning up to 0.035 diagonal on each side. Short open paths receive at least two intervals and cycles at least six. Intersect each plane with the accepted source mesh. Prefer closed contours containing the center, then choose the nearest boundary. If the center lies outside every contour, choose the nearest one and record the event. Each station represents one outline. [VTK plane cutting](https://vtk.org/doc/nightly/html/classvtkCutter.html)
3. Orient each outline consistently and sample it at equal perimeter distances. Match cyclic point indices by minimum summed squared distances between centered neighboring rings. Store the ring coordinates in the local frame and preserve the closing seam shift for cyclic guides. Connect corresponding edges with triangles and ear-triangulate the ends of each open loft. [VTK cap triangulation](https://vtk.org/doc/nightly/html/classvtkContourTriangulator.html)
4. Stencil the capped branches separately and combine their occupied voxels by union. Reuse the Phase 1 reference-aligned grids at 144 and 216, the 4,096 samples per surface direction, and the axis-aligned chord measurements. The largest IoU difference between the grids was 0.0076 or less. Mesh intersection checks use the existing CPU BVH checker on each continuous branch. [Evaluation code](../tools/cgal_loft/benchmark.py)

## Reproduce and edit

Use the Phase 1 Python dependencies and the built intersection checker. The archived profiles replay without the original triangle mesh. The OBJ export contains the capped branch meshes. The atlas shows the measured voxel union in the original benchmark frame. Normalized anatomical geometry derives from BodyParts3D, © The Database Center for Life Science, CC BY 4.0. [Attribution and source transforms](../inventory/ATTRIBUTION.md)

```sh
python tools/benchmark_cgal_loft.py
python tools/replay_cgal_loft.py benchmarks/cgal-loft/rib/profiles.zip runs/rib.obj
python tools/replay_cgal_loft.py benchmarks/cgal-loft/rib/profiles.zip runs/rib-wide.obj --group 2 --station 10 --scale 1.25
python tools/cgal_loft_figures.py
python tools/phase1_web/build.py
```

The benchmark writes a fresh comparison under `runs/cgal-loft-v1/` and reads the accepted normalized meshes. The figure builder replays the tracked records, verifies their fine-grid occupied voxel counts, and writes 128 matched views. To regenerate the complete atlas from scratch, first generate the original Phase 1 figures following the [reproduction guide](../experiments/phase1/README.md).
