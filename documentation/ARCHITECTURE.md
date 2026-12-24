# FRACTAL architecture

## Generation pipeline

- `config.py` defines the schema-1 JSON configuration and preset table. `plan.py` is pure Python. Both can run outside Blender.
- The layout uses bounded, jittered ring districts on a wider site lattice. Per-district random streams choose orientation and growth. Tower floors expand through at most four face slots per storey. The grammar reserves deck elevation bands and checks supporting host dimensions. Seed streams are scoped by subsystem and use SHA-256 with Python's local Random.
- Bridge candidates run between tower landing envelopes. Short, noncrossing, unobstructed routes join connected components first. Eligible redundant routes add variety. Circle-based object envelopes are conservative analytic tests, with separate tests for host mounting and vertically overlapping pods. The plan fingerprint covers engine version, exact config, and layout records.
- `mesh.py` batches indexed mesh construction. `kit.py` describes an original catalog of recipes and placement metadata. `scene.py` places reusable meshes, builds site-specific infrastructure, and stores a plan snapshot. Modular pieces are mesh instances via shared Blender datablocks. Site-specific surfaces, piers, bridges and cantilever frames remain editable.
- `materials.py`, `cinema.py`, and `io_ops.py` provide embedded procedural materials, imaging, the asset catalog, and GLB export. `ui.py` registers the Blender viewport panel and its operators. No external dependencies are needed.

## Extend the system

To add a style, add a preset in `config.PRESETS`. Set its appearance defaults and choose tower count, storey pitch, footprint multiplier and primary pod. To change the permitted grammar, update `plan.py` and its constraint tests before changing `scene.py`. Add new mesh variants to `kit.CATALOG` through a family recipe. A new catalog entry should have a unique id, display name, category, role-appropriate origin, and connection metadata. Record units and local axes. A pod mounts against the host along local -X, projects along +X, and has a +Z garden surface. Pedestrian deck pieces run along local X, with their walking surface near Z=0. The baked catalog records bounds in metres on each asset object.

Run `python -m unittest discover -s tests -v` from the repository. See the release report for the actual Blender build and check results. Example PowerShell commands from the repository:

```powershell
python scripts/write_presets.py
& $blender --factory-startup --command extension build --source-dir fractal_addon --output-dir release
& $blender -b --factory-startup -t 8 --python-exit-code 1 --python scripts/build_demo.py -- PRIME
& $blender -b --factory-startup -t 4 --python-exit-code 1 --python scripts/build_demo.py -- KIT
& $blender -b --factory-startup -t 4 --python-exit-code 1 --python scripts/batch_generate.py -- --output C:/path/to/batch-output presets/frontier.json presets/skyborne.json
$env:BLENDER_USER_RESOURCES = "C:/path/to/isolated-verification-profile"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/verify_blender.py -- C:/path/to/temporary-export-check
```

Set `$blender` to the Blender executable path. Replace PRIME with EDEN or NEXUS to reproduce the accompanying scene and rendered still. Add `geometry` after the preset to save a scene without rendering it. Backup Blender files and verification profiles are excluded from the source deliverables.
