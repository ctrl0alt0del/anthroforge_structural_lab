# Phase 3 · Reproduce boundary-guided simplification

The accepted Phase 2 input is the area-weighted E17 vote within the native CGAL shape-diameter patches. The connected equal-dimension regions and the original candidate boundaries are both retained. The four cases use the original CGAL exports for rib and femur and the original thinned MATTopo exports for hip bone and scapula. Input hashes are in the [published manifest](../../benchmarks/structural-simplification/manifest.json). The comparison uses the existing structural lab Python environment and the Release homology and intersection executables on Windows.

## Two arms and seven methods

1. Transfer each source face’s area to its Phase 2 owning medial centre. Choose the highest-area connected dimension region for each centre, then its highest-area patch within that region. Exact ties use the lowest ID. Centres with no owned faces take the nearest source-face centroid’s labels. The source face labels and candidate edge indices remain available independently of this approximation.
2. Use the connected dimension-region ID as the group in one arm. Use the nested native patch ID in the other. Keep every group on the original source. Neither arm cuts the bone at a patch edge.
3. **E07** runs the original one-pass terminal free-branch algorithm. A branch is eligible only if it shares one group through its attachment. Use length cutoffs of 0, 1, 3, 5 and 10% of the diagonal.
4. **E08, E09, E11, E12 and E13** recompute relative ball radius, surface coverage, scale persistence, vertex-star removal cost and equal-weight combined rank. Apply the same scores in both arms. Permit a directed contraction only within one group and only when the original link and local orientation tests pass. Retain 75%, 50% and 25% of the original centres in sequence. Cross-group connectivity can move within a group during reduction. Exact candidate boundaries remain on the source surface.
5. **E10** recomputes the digital scale axis at factors 1, 1.1, 1.25 and 1.5 on native grids of 96 and 144. It produces a ball cloud with no contraction correspondence. To test guidance, add the original triangles and free edges whose centres span groups, including their original radii. This protects the represented material where groups meet. The result can contain extra centres and primitives. Both arms use this same operation on the same base cloud.
6. Measure the solid on common PCA-aligned grids at 144 and 216 samples per diagonal. Compare original and reduced IoU, sampled surface P95, local chord errors, voxel Betti numbers and projected opening. The matrix records the original numerical fidelity screen separately from medial intersections. Abstract homology is defined for the edge/face methods. A cloud of scale-axis balls is assessed by its occupied solid. Sheet intersection counts only concern medial triangles.

The 56 operating points across the two arms use E07 at 5%, E10 at scale 1.25 on its 144 axis grid, and the five contractions at 50%. Face maps record up to three lost eligible probes per source face at 12.5%, 25% and 50% of the segment toward its original owning centre. Report the lost fraction among eligible probes, weighting each by its source-face area. These probe maps are finite samples and can miss fine surface changes.

## Acromion test

Freeze the original editor’s saved click and extended selection settings. The reference is used only for scoring and the explicitly labelled best-possible comparison. The starting patch is the area plurality of faces incident to the clicked vertex. Build patch adjacency weighted by total shared edge length. Enumerate connected unions containing that patch. The attachment rule minimizes squared boundary length divided by selected area, with a connected complement and at most half the source area. These conditions make it a protrusion candidate. Separately compute maximum area IoU over every connected union containing the seed, including ones larger than half the bone. Report precision, recall, IoU and the selected IDs. The atlas uses the editor’s saved camera for this case. [Saved seed and controls](../editor/scapula-example.json)

## Run

Use fresh output directories. From a clean checkout, recover the original editor inputs following the [unguided archive instructions](../phase2/README.md) before the acromion check. The four simplification jobs themselves read the tracked Phase 1 archives directly.

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:VTK_SMP_MAX_THREADS='2'
python tools/inventory.py verify --require-all
foreach ($trial in 'runs/p3-original', 'runs/p3-replay') {
    foreach ($bone in 'rib', 'femur', 'pelvis', 'scapula') {
        python experiments/simplification/run_simplification.py $trial $bone
        python experiments/simplification/evaluate.py "$trial/$bone"
    }
}
python experiments/simplification/acromion.py runs/p3-original
python experiments/simplification/evidence.py runs/p3-original runs/p3-replay runs/p3-publication
python experiments/simplification/atlas.py runs/p3-publication runs/p3-publication/atlas.html --figure runs/p3-publication/acromion-comparison.png
python -m unittest discover -s tests
~~~

Each sweep row gives the SHA-256 of its full-precision output, available as `<sha256>.ma` inside `geometry.zip`. The geometry archive deduplicates identical outputs. In `source-fields.zip`, each bone’s `source.npz` contains original face-order dimension, region and segment IDs, Phase 2 centre correspondence, centre groups, source vertex pairs at candidate edges and their adjacent source-face pairs. For each sweep setting, `lineage.npz` stores an output-centre-to-original `_origin` array and an original-to-output `_destination` array. Contracted centres map to their surviving destination. Pruned centres and newly generated scale-axis balls have −1 where no correspondence exists. The fine-grid `probe-loss.npz` has the eligible count and fourteen arm/method loss-count arrays. The scapula also includes its reference and candidate face masks. Array indices apply only to the indicated source and structural hashes. The original branch, SAT and contraction settings come from the [seven-method protocol](../phase2/protocol.json). [CGAL’s constrained simplification documentation](https://doc.cgal.org/latest/Surface_mesh_simplification/index.html) describes related boundary constraints on triangle surfaces. This experiment uses the lab’s mixed-complex operations.
