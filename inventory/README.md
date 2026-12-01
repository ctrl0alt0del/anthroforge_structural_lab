# Immutable research inventory

Four initial anatomical kinds: rib, femur, scapula, pelvis (one isolated hip bone by default; record assembly details in provenance). All four exact BodyParts3D mirror STL specimens are bundled and registered. Original mesh bytes are stored under `objects/sha256/` and registrations in `entries/`. The CLI never replaces existing records or blobs. All reads used for experiments should verify checksums first. New versions must use a new specimen ID, not replace the old one.

The original files are never remeshed or normalized in place. Derived geometry, tetrahedral meshes, results and reports belong in `runs/` or an external work directory. The inventory is a logical append-only local store, not hardware-enforced WORM; filesystem users can bypass it. Back up and commit or independently hash its records if stronger tamper evidence is required. Large assets can use separate storage; do not accidentally publish restricted specimen data.

## Pinned public dataset
See `bodyparts3d_sources.json` and `ATTRIBUTION.md`. Run `python tools/import_bodyparts3d.py` from the project root, or pass `--from-dir` for exact offline files. The pin catalog is not itself a registered specimen; actual mesh bytes must pass validation and be stored in objects/ before inventory verification succeeds.
