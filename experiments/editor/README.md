# Unified Structural Lab editor

Phase 3 uses one panel for feature selection, medial structure and restored surface preview. For the hip and scapula, leave **Sheet resolution** at full detail to inspect the native MATTopo mesh, or increase the tolerance in half-percent steps up to 7.5% of the bone diagonal. The slider recalculates when released. [Open the editor](http://127.0.0.1:63372/?phase=simplify&specimen=scapula) · [Earlier benchmark](http://127.0.0.1:63371/current-sheet.html)

[Open the local workspace](http://127.0.0.1:63372/). Choose the rib, femur, right hip bone or scapula. All four phases share the source coordinates and specimen. The live workspace and its experiments run from the editor service. The separate atlas also links into it.

![Phase 3 showing the restored scapula from the 194-face guided sheet at 5% tolerance](studio-workspace.png)

| Workspace | Controls and outputs |
|---|---|
| **Extraction** | Inspect the recorded CGAL graph or MATTopo medial mesh in a rotatable viewport, with an optional source shell. The recommended route is CGAL for rib and femur and MATTopo for hip bone and scapula. Switching extraction displays compares the existing results. The final classification and sweeps use the accepted route identified in the inspector. |
| **Classification** | Compare initial E17 with the final area vote, color native patches or connected regions, and toggle candidate edges. Click a face to read its labels. **Use this point for feature selection** carries the corresponding source vertex to the feature editor. |
| **Simplification** | Pick a feature on the source surface using the final dimensional regions and CGAL patch boundaries. Preview, apply and undo its removal. On a routed sheet, inspect the medial triangles or restore their radius-bearing surface. Native cuts remove their medial support. Surface-only relief transfers the change to medial radii as an approximation. The ZIP contains the selected native mesh, provenance and curve bindings where fitted. |
| **Coordinates** | Calculate on the original, the selected Phase 3 result or an applied edit. Curves expose all branches or tree diameters, measured rings, local width and per-station width, height and transverse guide offset. Compact regions expose a size edit. Sheets expose chart and solver choices, UV picking, thickness and bend. **Check displayed mesh** counts crossing pairs on the currently displayed and exportable coordinate triangles, including edits. The separate baseline and test-edit counts refer to the research protocol. |

**Save workspace** downloads a versioned JSON file with the source fingerprint, route, picked point, applied recipe, simplification settings, camera and coordinate edits. **Open workspace** reconstructs those choices against the local archives. A file opened for editing keeps changes separate from the default per-bone feature history. OBJ exports use the study source coordinate system. MA exports preserve native medial vertices, radii and connectivity.

**Experiments & tools** includes the guided loft, classification comparisons, simplifier and transfer matrices, historical coordinate charts, guided pilot, terminal branch and medial-radius editors. In a live tool, apply the edit and choose **Use applied edit in Phase 4** to carry its source-identified recipe into the main workspace. Worked bump and ridge variants remain available in the tools. The four anatomical baselines support the complete workflow.

For the scapula, **Use saved acromion point** with connected patches selects patches 5 and 10 and covers 12.44% of the source. The guarded cut removed 440 medial centres, exported 1,938, and had zero native sheet crossings. The reconstructed edited surface still yielded 2,696 opposing-wall middle-sheet crossings and 54.24% facing coverage in the live test. These counts concern different meshes. For the rib, E07 with a 5% cutoff gave 34 valid sections and zero baseline and protocol-width-edit crossings. A changed coordinate chart can be inspected and exported even when the whole region fails its research screen.

### Start the workspace

From the repository root use the lab Python environment, Release intersection and homology executables and the pinned local Three.js install described under [Running locally](#running-locally). The accepted Phase 2/3 archives supply the native workspace. The guarded feature and advanced tools also need the expanded [Phase 2 case files](../guided/README.md). For the optional blind-input trial, build its local files once with `python experiments/guided/publish_trial.py`. Start the editor with `.venv/Scripts/python.exe experiments/editor/serve.py --port 63372`. Existing direct example URLs and specialized tool routes are supported.

## Existing feature-removal tools

For the eight original surfaces, selecting a feature shows the Phase 2 dimensions, connected region IDs and number of native CGAL patches touched. These describe the selected source faces. For the rib and femur this readout uses the CGAL-centred Phase 2 run. For pelvis and scapula it uses MATTopo-centred E17. Controls retain the earlier classification. The editor’s own medial-removal prototype uses its original MATTopo input. Feature extent and removal still use the picker and its existing geometry checks. The ridge and added-bump variants have no matching classification.

The [single-click editor](http://127.0.0.1:63372/) accepts one point on the source surface. **Boundary offset** moves the orange outline along the mesh, as a percentage of the model diagonal. Drag left to shrink or right to extend. A positive offset also lets a point closer to the attachment select a protrusion that missed that point at zero. Release the slider to check removal.

- [Scapular acromion](http://127.0.0.1:63372/?example=acromion) opens at **+8%**. Return to zero to see the original tip selection. The enlarged patch covers 14.46% of the source surface, up from 9.72%. The sampled glenoid contact, coracoid tip, medial spine and inferior blade kept all their tested voxels. The offset sets the operator's intended boundary. Its anatomical extent has no independently traced reference.
- [Plate ridge](http://127.0.0.1:63372/?example=ridge) opens in **Raised detail** mode with a **25% relief fit radius** and **+0.5% boundary offset**. Lower the fit radius for a small bump. In Automatic mode the editor first looks for a protrusion with a closed attachment, then tries a raised detail around the click. Select Raised detail directly if a small bump lies on a larger recognized part.
- [Small femur bump](http://127.0.0.1:63372/?example=bump) opens zoomed to the selected bump with a 6% fit radius. **Focus selection** frames the orange region on any specimen. **Fit bone** restores the whole-object view.

![A click selects the ridge along its length on the source plate at left. The right panel shows the edited surface.](ridge-selection.png)

A protrusion edit exports the guarded MATTopo result as MA or OBJ. A raised detail edit fits a quadratic to the surrounding surface and lowers selected vertices to that surface wherever they stand above it. The fit uses area weights, robust reweighting and a connected crest refinement. The relief export is the edited source mesh as OBJ. Radius-guided one-click selection also appears in [ROI Scissor](https://doi.org/10.1111/cgf.14803). This trial uses a locally fitted surface for raised details. A fold, self-intersection or failed volume check keeps the surface selection visible and disables Apply. The comparison button switches the right view to the original of the same representation. Applied selections remember the seed, method, fit radius and boundary offset in the browser. Earlier saved clicks reopen with their original zero offset.

The [parameter checks](extent-results.json) compare the raised plate with its independently supplied smooth counterpart. Four clicks over the ridge selected identical faces. Every sample raised by more than 12% of peak height fell inside the extended selection. The net volume reduction was 89.4% of the added volume, with zero vertex motion outside the selected vertices. On the femur control a 6% relief radius selected 0.47% of the bone surface, including 93.8% of the measured bump vertices above the same relative-height threshold. The attempted cap folded and was rejected. To reproduce these results use `experiments/editor/check_extent.py` with the same three arguments as the acromion replay below.

## Original zero-offset trial

![The right scapula with the acromion selected on the left and the represented bone after removal on the right](acromion-selection.png)

The selector traces intrinsic distance contours from twenty farthest-point samples on the source mesh. It scores contour length relative to the areas on both sides. A candidate must have a local score minimum and one closed attachment loop. A click selects the best-scoring candidate containing that vertex. All specimens use the same settings. Examples supply a demonstration click, settings and camera for a known source fingerprint. The detection algorithm receives the mesh, click and settings. Single-click contour selection has prior work in [Dot Scissor](https://researchportal.hkust.edu.hk/en/publications/dot-scissor-a-single-click-interface-for-mesh-segmentation/), which uses concavity-aware harmonic fields.

The removal stage fits an attachment plane to the selected loop and peels connected MATTopo support on the selected side. Retained vertices keep their original coordinates and radii. Selection stays visible when deletion fails the geometry checks. A cut must remove at least 90% of the mapped centres, pass the existing sheet and two-grid topology checks, and remove one 26-connected region on the display lattice. It can step the cut back by one or two display voxels into the protrusion. On the scapula the first cut introduced a coarse-grid tunnel. One voxel of extra support at the root fixed that outcome.

The four acromion clicks, matching clavicle and humerus hashes, preserved regional probes and native export fingerprint are in the [measurement record](acromion-results.json). Clavicular contact includes scapular vertices within 2.66 mm of the minimum sampled vertex distance to the clavicle. Humeral contact uses a 3 mm distance from the sampled humerus vertices. Both neighboring meshes share the inventory coordinate frame. The indicated proximal extent is an investigator estimate. It has no independently traced anatomical outline. Generalization across specimens remains an open Phase 2 requirement.

To replay the checks, download the matching [right clavicle](https://raw.githubusercontent.com/Kevin-Mattheus-Moerman/BodyParts3D/main/assets/BodyParts3D_data/stl/FMA13322.stl) and [right humerus](https://raw.githubusercontent.com/Kevin-Mattheus-Moerman/BodyParts3D/main/assets/BodyParts3D_data/stl/FMA23130.stl) locally. Use the existing Phase 2 environment and run the following command from the repository root. BodyParts3D geometry is © The Database Center for Life Science, licensed under CC BY 4.0.

```powershell
.venv/Scripts/python experiments/editor/check_acromion.py path/to/FMA13322.stl path/to/FMA23130.stl runs/acromion-check.json
```

## Rejected terminal-branch experiment

The [terminal-branch experiment](http://127.0.0.1:63372/terminal-trial) previews graph-guided patches. Anatomical review rejected these as feature identities on the scapula. The left solid highlights the material that disappears in orange. The right solid is rebuilt from the surviving medial complex. Change the size preset, check individual projections, or use **Locate** to frame one candidate. **Apply removal** saves the choice in this browser. Undo restores the preceding applied selection. Export the applied structure as native MA or its represented solid as OBJ in source coordinates.

The [Y-branch example](http://127.0.0.1:63372/terminal-trial?case=branch) opens with one arm selected so the effect is visible immediately. It removes 346 medial centres and 25.87% of represented volume. The default scapula preview selects five of eleven candidate projections, each contributing at most 1% individually. Together they remove 230 of 2,378 centres, 532 of 4,831 triangles and 2.59% of represented volume. Replaying the applied selection starts from the original mesh.

![A Y-shaped solid with one arm highlighted in orange at left, and the same solid after removing the arm at right.](branch-removal.png)

## How a feature is identified

The editor reads terminal tip-to-junction chains from the matched CGAL graph using the lab's E07 extractor. It projects chain samples and the remaining guide samples onto original MATTopo centres. Shortest-path distances on the medial edges partition local support between the chain and the rest of the guide. The connected tip-side region is peeled where a vertex has a nonempty, tree-shaped link. This removes centres and incident simplices while retaining edges between surviving vertices, including free edges exposed by the cut. MA export copies the original vertex records for every survivor.

Candidate thresholds are shared by all specimens. A chain must span at least 1% of the input diagonal and at most 40% of the total guide length. The tip-side region can contain up to 35% of original centres, and peeling must remove its projected tip and at least 80% of that region. A candidate must remove at least eight voxels on the 160-cell display grid and make the original terminal guide point fall outside the represented solid. The initial 1% selection is a review preset based on individual occupied volume. A small projection can still have an important anatomical role.

A combined edit checks the selected and unselected guide tips, final sheet crossings, abstract homology and reconstructed solid topology at both Phase 2 resolutions. Ring and pelvis also use the existing opening checks. Both displayed solids use the same lattice. Orange is their actual occupancy difference. Positions and radii of surviving centres are preserved. The algorithm found candidates on scapula, rib and branching tube. It found no separable terminal support for the added femur bump or the long plate ridge. It does not identify the anatomical purpose of a projection.

Run `python experiments/editor/check_pruning.py experiments/editor/removal-results.json` from the lab root to reproduce the [ten-input results](removal-results.json). The check rereads every exported native complex and compares all coordinates, radii and connectivity with the in-memory result.

## Mesh reduction and radius editing

Open the [mesh and radius editor](http://127.0.0.1:63372/mesh-editor). The first femur example opens with the added bump selected and a pending 50% reduction. Move **Smoothing depth** to compare the orange output contour with the applied geometry and the source surface. **Apply step** commits the preview in this browser. **Undo last step** reverses it. **Export applied .ma** downloads the actual medial centres, radii, edges and sheet faces in the input coordinate system.

Select any original Phase 1 specimen to start with its MATTopo sheet. A budget alone simplifies it. In the input view, **Smooth point** creates a local radius edit and **Protect ridge** accepts a freehand stroke. Use the display menu to compare applied and candidate sheets or represented solids side by side. Camera motion and zoom are linked. The ridge plate also includes a ready-made stroke.

## Running locally

From the Structural Lab repository root, use its Phase 2 Python environment, native Release homology and intersection checkers, and expanded Phase 2 benchmark cases. The [pilot reproduction notes](../guided/README.md) describe how to recover the inputs. Three.js is MIT-licensed and its revision is pinned in the package lock. Run these commands from PowerShell.

```powershell
Push-Location experiments/editor
npm.cmd ci --ignore-scripts --no-audit --no-fund
Pop-Location
.venv/Scripts/python experiments/editor/serve.py
```

The service binds to loopback. Set `AFLAB_THREE` to an existing installation of the pinned Three.js package to reuse it. The UI and libraries are served locally.

## Geometry and timing

Each recipe replays from the original medial sheet using E13 ranks and the pilot's guarded contractions. The selectable targets are 50%, 75% and 100% of original vertices. The interface reports the achieved count, including cases where validation or locked regions require a higher count. Results pass final sheet crossing and abstract topology checks. The ring and pelvis also pass the pilot's two-grid opening checks. Volume overlap compares the output solid with the source at the Phase 2 fine resolution. The display solid is sampled at 128 cells per reference diagonal.

A smooth mark scales the pilot's estimated medial-radius decreases at ten-percent increments. Overlapping edits use the maximum requested decrease at each original centre. A protected stroke fixes its supporting centres and their incident triangles. The editor also protects radii on those centres and their neighbors. Local smoothing can still remove underlying material. Inspect the section before applying a step.

The local cut samples the source surface and medial solid in a plane through the selected point. On a ready smoothing preview, moving the slider redraws a precomputed section immediately on the current candidate connectivity. The server then rechecks the proposed 3D geometry and replaces the preview. Applying is enabled only after that parameter setting finishes validation. Changes in the global shape can be smaller than one display voxel.

Applied steps persist per specimen and source signature in this browser. Export the applied mesh for use in another tool. The comparison datasets and extractor outputs stay read-only.

## Verified prototype outcomes

The original scapula reached 1,189 of 2,378 medial vertices with zero detected final sheet crossings. On the worked femur, applying the supplied point at full estimated depth exported a mesh byte-for-byte equal to the guided pilot's archived output. A browser check exercised a manually drawn ridge stroke, both solid and sheet views, live depth feedback, apply, reload, undo and download. An unmarked 50% request on each of the ten available inputs produced a candidate that passed the endpoint checks.

## Phase 5 primitive controls

Open **5 · Primitive fitting**, choose a region and compare candidates. The published study uses the uncut 5% MATTopo sheets and the original CGAL guides. On a sheet bone choose **Current Phase 3 sheet and feature edit** to fit the selected resolution and applied feature. Changing to this input runs the comparison locally. The panel identifies the active input and reports a reason when a candidate fails.

Click a gold handle or select it from the list. Change displacement or local size and release the slider to rebuild the solid and recheck the geometry. Sheet handles support normal and two in-plane directions. Switch between the medial control sheet and restored solid or overlay the original source. Undo reverts the last handle edit during the session. Save and open workspace retain candidate controls. Export primitive saves evaluated parameters, source identity and checks. [Open Phase 5](http://127.0.0.1:63372/?phase=fit&specimen=rib) · [Measured comparison](../../docs/phase5-results.html)
