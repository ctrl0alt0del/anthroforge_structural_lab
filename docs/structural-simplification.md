# Phase 3 · Simplification with candidate boundaries

The live editor uses the final dimensional regions and CGAL patches for default feature selection and sheet coarsening. A full-resolution setting bypasses coarsening. Reconstruction samples the minimum sphere power over each medial simplex on a 216-cell reference scale and interpolates its zero crossing. [Editor workflow](../experiments/editor/README.md) · [Sheet algorithm](../experiments/sheet_simplification/CURRENT-SHEET.md)

On four manually marked hip contours the current test moves shared rim and junction attachments. At full relaxation with a separate 3% movement limit, three marked paths came within 0.5% of their local guide. The left spike remained at 1.87%. [Matched views of the four sites](seam-relax.html) · [Eight-run comparison](../benchmarks/phase3-1/seam-relax.json)

The 5% sheet detail study tests removal of small rim and junction islands, then fits the surviving curves. At 1.5% curve deviation with unrestricted footprint, straightening whole inward notches and outward bulges reduced mean excursion height from 1.15% to 0.65% of the diagonal on the scapula and from 1.77% to 0.91% on the hip. The atlas compares the same stretches after the earlier tip-rounding treatment. [Inspect the curves](detail-cleanup.html) · [Measurements and reproduction](../experiments/sheet_simplification/DETAIL-CLEANUP.md)

The rim and junction experiment reconstructs low-poly patches from the native curves on the original MATTopo sheet. At the 2% cleanup setting, the scapula used 853 faces and the hip used 1,064. Both lost about 10% of their projected area in one edge-on view. [Inspect the shapes](rim-network.html) · [See the measured tradeoffs](../experiments/sheet_simplification/RIM-NETWORK.md)

**Phase 3.1** tests how far the original MATTopo sheets themselves can be reduced under geometric tolerances. The first seven methods and their E11 control remain available below. [Interactive comparison](phase3-1.html) · [Phase 3.1 findings and reproduction](../experiments/sheet_simplification/README.md)

**The scapula’s candidate patches isolated most of the saved acromion selection.** Starting from the clicked patch, a short-attachment rule joined patches 5 and 10. They covered **84.24%** of the reference, with **97.92% precision** and **82.76% intersection over union (IoU)**. The single clicked patch covered 14.65% of the reference. The final 2D dimensional region covered the entire scapula. [Open the interactive comparison](http://127.0.0.1:63371/phase3.html) · [Offline atlas](structural-simplification.html)

![Editor selection, single clicked patch, and the two-patch acromion candidate in the same view.](../benchmarks/structural-simplification/acromion-comparison.png)

The editor reference spans 14.46% of source area. The two-patch candidate spans 12.44%. The rule uses the click and the length of a candidate’s attachment relative to its area. An independent exhaustive comparison using the editor reference chose the same pair. Recovering more of this particular reference at equal or better IoU would require cutting inside a patch. The reference is the established extended editor pick on this specimen. Its anatomical attachment has no independent annotation. [All four selection comparisons](../benchmarks/structural-simplification/acromion.csv)

## Seven methods on four bones

The final Phase 2 map supplies a dimension, connected region, native patch and owning structural centre for every source face. The comparison keeps the extracted CGAL graphs on the rib and femur and the thinned MATTopo meshes on the right hip bone and scapula. The first arm uses the final dimensional regions. The second also uses the candidate patch boundaries. Both arms use identical original geometry, scores and settings. Outputs preserve the original face map and an indexed list of candidate edges. [Final Phase 2 input](phase3-results.md#current-four-bone-result) · [Source and boundary fields](../benchmarks/structural-simplification/source-fields.zip)

The table gives **source-solid volume IoU** at the 216 grid with patch guidance. For E07 the terminal-length cutoff is 5% of the source diagonal, E10 uses the 144-grid scale axis at scale 1.25, and the other five methods retain 50% of medial centres. The original column measures the solid represented by the input structure. A thin CGAL graph with inscribed radii can substantially underfill a source bone.

| Bone | Original | E07 length | E08 radius | E09 coverage | E10 scale axis | E11 persistence | E12 removal cost | E13 combined |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Rib | 46.11% | 45.95% | 45.76% | 46.43% | 61.98% | 46.00% | 45.92% | 46.13% |
| Femur | 38.78% | 38.78% | 40.34% | 39.00% | 59.60% | 37.89% | 38.72% | 39.04% |
| Right hip bone | 97.30% | 97.30% | 88.47% | 96.80% | 71.61% | 95.17% | 96.62% | 96.18% |
| Scapula | 96.26% | 96.26% | 82.43% | 95.67% | 67.70% | 90.55% | 95.48% | 94.65% |

- **Rib and femur.** The five half-budget methods reached 99 and 76 centres respectively. Their fidelity changes passed the existing relative screens on both grids. E10 represented more of each bone, at a cost of 3,844 centres for the rib and 7,213 for the femur. This scale-axis result is a different representation from a reduced path.
- **Hip bone.** E09 retained 96.80% volume IoU, and its projected opening remained fully covered at the fine grid. It had 22 medial-triangle crossings. All five half-budget patch-guided outputs had crossings. E10 retained 78.96% of the projected opening at the fine grid.
- **Scapula.** E07 found no eligible free terminal branch and left the sheet unchanged. E09 retained the most volume overlap among the five half-budget methods, with 18 medial-triangle crossings. Patches improved E08 overlap from 80.54% to 82.43% but increased its crossing count from 6 to 10. E13 changed from 94.62% to 94.65% overlap and from 16 to 17 crossings. No half-budget sheet qualified for automatic use.

Three budgets for each of the five contraction methods, five E07 cutoffs and eight E10 resolution/scale pairs give 28 settings per bone and arm. All **224 settings** were evaluated at both 144 and 216 samples per diagonal. Independent replays reproduced their geometry, both-grid measurements and fine-grid loss maps. [Full experiment matrix](../benchmarks/structural-simplification/sweep.csv) · [Output geometry keyed by its SHA-256 in the matrix](../benchmarks/structural-simplification/geometry.zip)

## Does any method actually remove the acromion?

At the comparison settings, the largest measured loss **inside** the editor reference with patch guidance was E09 at **2.76%** of eligible material probes, versus **1.43%** elsewhere. E08 lost **1.95%** inside and **17.53%** elsewhere. E13 lost **1.99%** inside and **4.01%** elsewhere. Thus the boundary grouping provides a useful selectable part, while these general-purpose simplifiers provide little selective acromion removal. The experiment leaves the original source bone intact.

Each face has three samples toward its Phase 2 medial centre. Eligibility requires support by both the source solid and the original medial representation at the fine grid. An eligible probe is lost if the simplified solid no longer contains it. Fractions are weighted by original face area. On the scapula 89.06% of potential probe weight inside the selection and 82.61% elsewhere was eligible. These numbers describe sampled support rather than removed anatomical volume. The atlas also displays each actual reconstructed solid with whole-volume gains and losses. [Per-patch and acromion measurements](../benchmarks/structural-simplification/patch-loss.csv) · [Methods and reproduction](../experiments/simplification/README.md)

The follow-up Phase 4 experiment tested every simplified model and measured the acromion candidate and remaining blade separately. The rib gained a passing ordinary branch loft. The femoral shaft and both flat bones still failed. [Paired Phase 4 comparison](phase4-transfer.html) · [Measured causes](phase4-results.md#does-the-final-phase-3-improve-phase-4)
