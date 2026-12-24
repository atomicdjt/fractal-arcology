# FRACTAL 0.1.0 preview

Download the installable ZIP and complete preview from the [v0.1.0 release](https://github.com/atomicdjt/fractal-arcology/releases/tag/v0.1.0).

FRACTAL is a Blender extension for generating editable, seeded arcology environments. Six presets share a planning and geometry engine with connected pedestrian decks, tower modules, landscape, and optional transit systems.

## Install

1. Use Blender 5.2 or later. This preview was tested on Blender 5.2.1 LTS for Windows.
2. Open **Edit → Preferences → Get Extensions**. Open the menu and choose **Install from Disk**.
3. Select `extension/fractal_arcology-0.1.0.zip` and enable FRACTAL if needed.
4. In the 3D Viewport, press **N**, open the **FRACTAL** tab, choose a preset, then select **Generate / Regenerate Environment**.
5. Start with the Preview tier. Use **Scene Operations → Apply Lighting and Render Settings** and press **Numpad 0** for the camera view. Press **F12** to render.

Use **Create Cinematic Fly-through** for the editable camera animation. The Files controls save and load settings and export generated geometry as GLB. See [the user guide](documentation/USER.md) for details.

## Examples

- [Prime aerial](renders/prime-aerial.png)
- [Prime courtyard](renders/prime-courtyard.png)
- [Eden](renders/eden-estuary.png)
- [Industrial Nexus](renders/nexus-estuary.png)
- [Prime solid view](renders/prime-solid.png)

The editable example scenes are in `scenes/`. The `asset_library/` folder contains the native 56-item architectural kit and its catalog file. Add that folder as a Blender asset library or open the .blend directly.

## Scope and limitations

The extension is a preview for scene exploration. Structural supports are visual designs without engineering certification. Validation covers planned footprints, attachments, broad-phase clearance and pedestrian connectivity. It does not certify every decorative mesh, arbitrary user edits, or all transitions. Transit vehicles and cabins are static. Interiors, vegetation and close-up materials are simplified. The camera fly-through is editable, and a rendered movie is not included. GLB export carries geometry, with limited material fidelity for Blender-specific procedural shaders.

## Source, license and verification

The extension includes its Python source and manifest. The matching unpacked source and planning tests are in `source/`. The project's declared license is GPL-3.0-or-later. Read [LICENSE](LICENSE), [NOTICE](NOTICE.md) and [provenance](documentation/PROVENANCE.md).

The recorded checks and a clean-profile Blender verification script are in `verification/`. See [validation report](VALIDATION.md) for exact test scope and remaining limitations. Blender itself is not included.
