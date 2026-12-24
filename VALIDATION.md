# FRACTAL 0.1.0 validation

## Checks performed

- Blender 5.2.1 LTS on Windows validated the extension manifest and installed and enabled the ZIP in an isolated user profile.
- Seven Python planning tests passed.
- Native generation, validation, lighting, camera animation, regeneration and removal passed. An unrelated scene object survived regeneration and removal.
- GLB export and re-import succeeded with 38 mesh definitions in the test export.
- All six presets passed at seeds 42 and 58, for 12 generated scenes. All 56 catalog assets had geometry and mount metadata.
- The three example scenes and architectural kit opened with automatic script execution disabled. No external image, font, sound or linked-library dependencies were found.
- The extension source matches the unpacked source in this repository. The ZIP and file checksums were verified.

## Limits

The tests used one Windows workstation and Blender build. Other operating systems and Blender versions, interactive viewport performance and independent hands-on review remain unverified.

Validation covers planned footprints, attachments, broad-phase clearance and pedestrian connectivity. It does not certify structural engineering or every decorative mesh and edit. Transit is static. Close-up vegetation and interiors are simplified. Blender-specific procedural materials may differ after GLB export.

The `verification/` directory contains the recorded results and a clean-profile verification script.
