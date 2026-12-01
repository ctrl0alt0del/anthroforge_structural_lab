# Phase 2 medial simplification editor

Open the [local editor](http://127.0.0.1:63372/). The first femur example opens with the added bump selected and a pending 50% reduction. Move **Smoothing depth** to compare the orange output contour with the applied geometry and the source surface. **Apply step** commits the preview in this browser. **Undo last step** reverses it. **Export applied .ma** downloads the actual medial centres, radii, edges and sheet faces in the input coordinate system.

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
