# Phase 2 feature removal

The [scapula editor](http://127.0.0.1:63372/) previews deletion of whole terminal projections. The left solid highlights the material that disappears in orange. The right solid is rebuilt from the surviving medial complex. Change the size preset, check individual projections, or use **Locate** to frame one candidate. **Apply removal** saves the choice in this browser. Undo restores the preceding applied selection. Export the applied structure as native MA or its represented solid as OBJ in source coordinates.

The [Y-branch example](http://127.0.0.1:63372/?case=branch) opens with one arm selected so the effect is visible immediately. It removes 346 medial centres and 25.87% of represented volume. The default scapula preview selects five of eleven candidate projections, each contributing at most 1% individually. Together they remove 230 of 2,378 centres, 532 of 4,831 triangles and 2.59% of represented volume. Replaying the applied selection starts from the original mesh.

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
