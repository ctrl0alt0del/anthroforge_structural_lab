# Can a click remove a bump and a stroke keep a ridge?

**The stroke protected the selected ridge. One perfectly placed click did not reliably recover the surface beneath a bump.** On the femur, the click brought residual bump contrast down from 32.9% to 15.8%, inside the 20% target. It also cut away 306 of 1,952 nearby interior samples that both unmarked outputs contained. The 15.7% loss exceeded the 5% tolerance.

[Open the working simplification editor](http://127.0.0.1:63372/) · [Open the blind marking trial on the local atlas](http://127.0.0.1:63371/guided-input/) · [Frozen pilot protocol](../experiments/guided/protocol.json) · [Per-specimen results and timings](../benchmarks/guided-pilot/results.json)

## What we actually tested

Eight specimens each have a raised mesh with an added bump and a known smooth counterpart. For this geometric test, the script placed one click at the generator’s recorded centre. The fitting code received the raised mesh, its MATTopo result and the clicked vertex. It had to estimate the bump’s footprint and removal depth. A ninth input was an independently extracted synthetic plate with a long ridge. The script drew a stroke along the visible crest on that raised surface. The smooth counterparts were reserved for paired scoring.

Three runs separate the contribution of the mark from the contribution of intersection checking. **Historical** is the original automatic E13 result at the half budget. **Guarded automatic** retries E13 with local vertex locks when triangles cross, then accepts a larger mesh if necessary. **Marked** adds the click or stroke to the same guarded method. Both guarded conditions use the same separately reduced smooth counterpart to measure feature contrast.

## One click to smooth

The click defines the centre of a disk measured along surface edges. Within the disk the solver estimates a smoother surface while keeping the surrounding mesh fixed. It then reduces medial sphere radii according to the local change in boundary clearance. A single MATTopo sphere can support several sides of a thin shape. Shrinking that sphere affects each side it supports.

![Residual bump contrast before and after a centred click for all eight raised inputs](../benchmarks/guided-pilot/residual.png)

Each residual percentage is the fraction of probes in the added layer that the raised output contains and its smooth counterpart excludes. Lower is better for a bump. To measure overcutting, we reflected probes just inside the hidden smooth surface and counted the ones initially present in both guarded unmarked outputs that disappeared after the click. Each percentage uses that specimen’s eligible neighborhood samples as its denominator.

| Raised input | Historical residual | Guarded automatic | With click | Nearby interior samples lost | Medial vertices kept |
|---|---:|---:|---:|---:|---:|
| Bent plate | 94.6% | 94.2% | 2.7% | 33.0% | 50.0% |
| Branching tube | 48.9% | 98.1% | 64.3% | No eligible samples | 77.6% |
| Curved tube | 93.9% | 89.2% | 0.0% | 99.8% | 50.0% |
| Femur | 58.0% | 32.9% | 15.8% | 15.7% | 69.3% |
| Pelvis | 53.9% | 55.8% | 55.5% | 0.03% | 75.0% |
| Rib | 88.2% | 89.0% | 45.3% | 0.95% | 75.0% |
| Ring | 91.5% | 91.8% | 2.2% | 10.6% | 75.0% |
| Scapula | 23.2% | 23.2% | 13.4% | 1.11% | 50.0% |

Seven bumps had enough contrast in the original MATTopo pair to score. Three passed the original feature rule, which requires residual contrast at most 20% and a 95th-percentile medial-centre shift at most 2% of the specimen diagonal. All three exceeded the local loss limit. The bent plate also exceeded the centre-shift limit at 2.53%. None of the seven passed both feature and preservation checks. On the scapula, only 39.0% of original probes distinguished the bump, below the 50% threshold for an interpretable test. The branching tube had no common occupied inward probes, so a local-loss percentage is unavailable there.

![Two real cross-sections comparing unmarked and marked outputs against the raised and hidden smooth surfaces](../benchmarks/guided-pilot/local-cuts.png)

The circles locate the sections. Both panels of a row share coordinates in normalized model units. Green is material represented by the output. On the femur the clicked result approaches the hidden contour at the peak but falls below it on the flank. On the curved tube the output recedes below the entire displayed window. Its fine-grid volume overlap with the hidden smooth surface falls from 94.26% to 88.06%. The femur's whole-shape overlap rounds to 96.56% both ways, so that metric alone misses the local damage.

## One stroke to keep

The stroke is a named polyline of raised-surface vertex IDs. Successive samples are connected along mesh edges, and the solver finds which original medial spheres support a narrow ribbon around that path. It locks those spheres and their immediate neighbors during reduction. The stored mark can be reapplied to the same fingerprinted input.

![Top view of the actual synthetic plate with the surface stroke and the protected medial sphere centres](../benchmarks/guided-pilot/ridge.png)

The guarded automatic result already preserved **98.54%** positive ridge contrast. With the stroke this rose to **99.32%**, at the same **858 of 1,715** medial vertices. Across the three lengthwise thirds, the marked output retained **99.85%, 99.93% and 99.93%** of the initially positive probes. All **23 selected sphere centres and their 121 incident triangles** were recovered in the output with their original connectivity. This establishes an explicit protection control on this plate. Whether a stroke helps preserve an anatomical scapular spine across specimens remains open.

## Sheet integrity, size and cost

All 27 accepted final sheets had the expected abstract topology and zero triangle crossings detected by the native checker. Every output reproduced byte-for-byte in a separate run. The checker validates the final sheet and inspects rejected proposals. Tentative edge contractions between checkpoints are outside this test. Ring and pelvis both retained a single tunnel in the reconstructed solid on both grids. The marked ring retained 99.57% and 99.78% of reference opening pixels at resolutions 144 and 216. The pelvis retained 100% on both. [Geometry and replay verification](../benchmarks/guided-pilot/verification.json)

Four of nine marked outputs reached the half-vertex target. The remaining five kept 69.3–77.6% of their starting vertices. The ring needed 1,274 vertices to pass the checks, and the femur needed 1,562. Every guarded bump and ridge pair has both grids’ overlap, surface distance, thickness, voxel topology, failed checks and actual vertex counts in the result file. Across the nine marked variants, only the rib and ring met every fidelity threshold at both grids relative to their respective original raised complexes. Neither reached the half budget. [Detailed measurements](../benchmarks/guided-pilot/results.json)

Computing a centred click’s target and updated radii took **0.03–0.66 seconds** on this machine. Computing ridge protection took **0.013 seconds**. Full marked proposals including reduction, retries and validation at both grids took **0.82–4.22 seconds** after loading inputs. These wall times came from local batch runs and exclude initial extraction, E13 scoring and human interaction. The browser trial measures active viewing and marking separately, allows an explicit skip, and exports the decisions. Human success rate and time remain unmeasured.

## What to try next

For a feature that must survive, a stroke already expresses a precise, verifiable constraint. For removal, the operator supplied the exact centre and the solver still had to guess how deep to cut. A useful next experiment is to let the operator outline the foot of the bump and adjust a single depth handle in a live cross-section. The femur and curved tube provide known failure cases for testing that extra input against the same hidden contours and interior probes.

[Reproduction commands](../experiments/guided/README.md) · [Archived medial meshes](../benchmarks/guided-pilot/meshes.zip) · [Phase 2 automatic comparison](phase2-results.md) · [Geometry attribution](../inventory/ATTRIBUTION.md)
