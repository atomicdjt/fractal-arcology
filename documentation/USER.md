# FRACTAL user guide

## Generate and iterate

The **Layout** section controls the footprint per district, site count, seed, density, maximum core height, and pod growth. Seed takes a nonnegative integer. Choosing a preset reinitializes the other settings to its defaults and keeps the seed. Enter a seed or use **New Random Seed**, then regenerate. A saved settings file records all controls. Keep the extension version with the configuration for reproducibility.

**Infrastructure** applies to two public deck levels at 24 m and 44 m. Skybridge Frequency controls coverage and the chance of additional links. A connected set of primary bridges is mandatory on both levels. Transit Density and Express Elevator Frequency are probabilities. Some seeds can omit these systems. Courtyard Size adjusts the tower setback from the district center.

**Environment** changes the distribution of gardens, planting, selected furniture and detail, palettes, and atmosphere. Apply Lighting and Render Settings after changing time of day. This changes Blender's active World, render engine, resolution, quality, and color transform. Photography lights and camera objects belong to the generated collection.

Preview reduces geometry detail and vegetation. Standard includes finer kit meshes, detail work and representative interiors. Cinematic increases render resolution and sampling and adds plaza detail. **Share Mesh Data** uses linked mesh datablocks. Disable it when editing each instance's underlying geometry separately. The object budget applies both to preflight planning and execution. If a configuration exceeds it, try fewer districts, less expansion or Preview.

## Manage scenes

Generation stages a replacement before removing the previous marked root. Blender associates generated objects and collections with FRACTAL using custom properties. Keep hand-edited architecture or user content in a separate collection before deliberately rebuilding a generated district. Blender undo is available for the scene operators. **Rebuild from Saved Settings** uses the settings stored with the generated environment. **Rebuild Selected District** restores the selected object’s district from its stored plan while preserving the cross-district network. **Validate Environment** checks the saved plan and detects a changed mesh-object count. It cannot certify arbitrary edits to generated meshes.

## Use exported content

Export creates a binary glTF file with visible generated meshes. It preserves Blender selection and active object on return. Blender procedural textures, World shaders, compositor and render settings are Blender-specific. To preserve procedural appearance in another application, bake the required textures before handoff. The native demonstrations carry the procedural source materials and animated camera.

## Render the demonstrations

Open the .blend, choose a camera in the Scene properties, and render with F12. The setting in the demos is Cycles CPU. The file contains the animated camera and its 241-frame range. A rendered movie is not included. The supplied stills and solid render are in `renders/`.
