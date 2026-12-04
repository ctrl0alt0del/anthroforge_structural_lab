# Phase 5 primitive fitting

The four-bone experiment fits the Phase 5 dictionary to the routed structures and compares each evaluated primitive with the source. The published input uses the uncut 5% patch-guided MATTopo sheets and the original CGAL guides with final patch-voted regions. The editor can refit the current MATTopo resolution and applied feature. [Illustrated results](../../docs/phase5-results.html) · [Measurements](../../benchmarks/phase5/matrix.csv)

## What the parameters describe

- **Single curved plate.** Fit an area-weighted quadratic height and radius field in the principal plane of the native sheet. Choose three, four or eight vertices around its projected convex hull by greatest chord deviation. Fit one quadratic radial Bézier curve from each corner to the shared centre, then interpolate between neighbouring curves. The rim, bend and centre controls each have a 3D position and medial radius. This tests 7, 9 and 17 controls on the full bone. A single convex footprint cannot encode a hole or overlapping sheet branches.
- **Panelled plate and trimmed-spline candidates.** Triangles give the exact medial control. Grow adjacent triangles into disks with at most four or eight rim vertices for the polygon candidates. The trimmed candidate uses Phase 4's native disk partition and uniform UV domains. Trace shared boundaries once, split at changes in panel incidence and approximate their position/radius paths within a diagonal-relative budget. Harmonic interpolation fills panel interiors. Thin-plate splines fill trimmed interiors, promoting a sample to a control when its position or radius exceeds the budget. Coarse and fine fits use 3.5% and 1%. A constrained variant pins displaced vertices implicated in medial crossings or collapsed triangles and refits. A further alternative refits the shared radii to inward source-surface distances by bounded least squares. Each candidate is evaluated independently. [SciPy thin-plate spline implementation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.RBFInterpolator.html) · [Bounded linear least squares](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.lsq_linear.html)
- **Plate representation.** The portable record stores control positions/radii, panel face IDs, indexed tessellation and sparse evaluation weights. An edit updates every sample sharing a handle. Reconstruction uses the existing continuous medial-ball envelope at 216 samples per diagonal. The parameter count measures free geometry scalars. Topology, fixed tessellation and weights also take storage. Disk panels may be necessary to cover a single 2D region.
- **Sweeps.** Use the longest tree guide in the classified region, Phase 4's transported station frames and real 32-point source sections. Fit ellipse or eight-point profiles at 4, 8, 16 and up to 32 stations. Match adjacent rings by cyclic shift, connect them and cap the ends. Count three independent orientation parameters per orthonormal frame in addition to its centre and profile parameters. A missing guide is recorded explicitly.
- **Compact solids.** Fit the centre, three semiaxes and optional two superellipsoid exponents to 4,096 deterministic area samples in the region principal frame. Minimize radial surface residuals by bounded least squares. Evaluate the surface on a subdivision-3 icosphere.
- **Attachments.** Keep source edge IDs on each mixed-region seam. Compare the closest points on both independent fitted surfaces at shared source vertices. Record missing neighbours and the largest and P95 separation. Femoral head and shaft remain separate solids.

## Comparison screen

Distances use the original bone bounding-box diagonal for every region. In both directions we measure 4,096 deterministic area samples plus every referenced mesh vertex against the opposing triangles. Report P95 for the random samples and the maximum over all probes. The maximum is sampled. Each candidate must stay within 5% on the skin and any source-region interface. For plate fitting, medial position and radius must also be within 5% of the chosen structural input. At matching connectivity these use corresponding vertices. Independent single-plate domains use vertices and triangle centroids in both directions with barycentrically transferred radii.

Check closed, consistently wound, single-component skin, expected Euler characteristic, zero crossings and zero collapsed medial triangles. Repeat those embedding checks after a 1% diagonal handle move and 10% local size increase. The test chooses the interior handle nearest the mean control position when available, otherwise the nearest available control. A compact handle translates the centre along an axis and scales that semiaxis. A sweep handle moves one station and changes its width. A sheet handle moves along its local normal and scales its medial radius. A test edit establishes that one measured edit worked.

For whole sheets, measure volumetric IoU, P95 relative voxel-chord thickness error and projected opening retention against the reference skin on the same 216 grid. Require at least 80% overlap with the largest measured projected reference opening when it subtends at least the area of a disk of diameter 5% of the reference diagonal. IoU and chord error are separate diagnostics. Regional capped fits use the source region as the distance target and spherical boundary topology. A whole MATTopo solid includes all routed geometry, including any attached region classified as 1D. Its guide eligibility is checked separately.

Choose the passing candidate with the fewest independent fitted parameters, breaking ties by sampled maximum error. When none pass, the editor shows the closest measured candidate with a failure label. Acceptance across the four-bone inventory remains open.

On the known Phase 0 bent-plate generator, the coarse trimmed spline used 12 four-scalar handles, passed the local edit and reached 2.70% maximum sampled skin error with 65.40% volume IoU. The verification manifest records the positive control separately from the four anatomical runs. The generator supplies an indicative medial sheet and radii. The absolute volume overlap is a separate limitation even when the diagonal-relative screen passes.

## Replay

Use the lab Python environment and Release intersection executable from the repository root. The publisher requires byte-identical decompressed fit records from independent processes. The four small gzip files contain all editable parameters. See the verification manifest for package versions and hashes.

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:VTK_SMP_MAX_THREADS='2'
python tools/inventory.py verify --require-all
foreach ($run in 'runs/phase5-fitting-v1/first','runs/phase5-fitting-v1/replay') {
    foreach ($bone in 'rib','femur','scapula','pelvis') {
        python experiments/phase5/study5.py $run $bone
    }
}
python experiments/phase5/publish5.py runs/phase5-fitting-v1/first runs/phase5-fitting-v1/replay
python -m unittest discover -s tests -q
python tools/inventory.py verify --require-all
~~~
