"""Verify the packaged FRACTAL extension in an isolated Blender profile."""
import importlib
import json
from pathlib import Path
import sys
import time

import bpy

archive, runtime = map(Path, sys.argv[sys.argv.index("--") + 1:])
archive = archive.resolve()
runtime = runtime.resolve()
runtime.mkdir(parents=True, exist_ok=True)
started = time.perf_counter()
bpy.ops.wm.read_factory_settings(use_empty=True)
repos = bpy.context.preferences.extensions.repos
repo = next((r for r in repos if r.source == "USER" and not r.use_remote_url), None)
if repo is None:
    repo = repos.new(name="FRACTAL release verification", module="fractal_verification")
print("FRACTAL_REPO", repo.module, repo.directory, flush=True)
if not Path(repo.directory).resolve().is_relative_to(runtime):
    raise RuntimeError("Refusing to install outside the isolated verification directory")
assert bpy.ops.extensions.package_install_files(
    filepath=str(archive), repo=repo.module, enable_on_install=True
) == {"FINISHED"}
package = f"bl_ext.{repo.module}.fractal_arcology"
assert package in bpy.context.preferences.addons
config = importlib.import_module(package + ".config")
scenes = importlib.import_module(package + ".scene")
plan = importlib.import_module(package + ".plan")
kit = importlib.import_module(package + ".kit")
scene = bpy.context.scene
settings = scene.fractal_settings
settings.preset = "FRONTIER"
settings.tier = "PREVIEW"
assert bpy.ops.fractal.generate() == {"FINISHED"}
outside = bpy.data.objects.new("Independent test annotation", None)
scene.collection.objects.link(outside)
assert bpy.ops.fractal.tools(action="VALIDATE") == {"FINISHED"}
settings.seed = 42
assert bpy.ops.fractal.generate() == {"FINISHED"}
assert outside.name in scene.collection.objects
assert bpy.ops.fractal.tools(action="LIGHTING") == {"FINISHED"}
assert bpy.ops.fractal.tools(action="FLIGHT") == {"FINISHED"}
assert scene.camera.animation_data.action
glb = runtime / "frontier.glb"
assert bpy.ops.fractal.file(action="EXPORT", filepath=str(glb)) == {"FINISHED"}
data = glb.read_bytes()
assert data[:4] == b"glTF"
size = int.from_bytes(data[12:16], "little")
gltf = json.loads(data[20:20 + size])
assert gltf["meshes"]
assert bpy.ops.fractal.tools(action="REMOVE") == {"FINISHED"}
assert outside.name in scene.collection.objects
import_scene = bpy.data.scenes.new("GLB reimport test")
with bpy.context.temp_override(scene=import_scene, view_layer=import_scene.view_layers[0]):
    assert bpy.ops.import_scene.gltf(filepath=str(glb)) == {"FINISHED"}
    assert any(o.type == "MESH" for o in import_scene.objects)
bpy.data.batch_remove(ids=[import_scene, *list(import_scene.objects)])
matrix = []
for name in config.PRESETS:
    for seed in (42, 58):
        print("FRACTAL_CASE", name, seed, flush=True)
        c = config.preset(name, seed)
        root, p = scenes.generate(scene, c)
        assert not plan.validate(p)
        assert root["fractal_fingerprint"] == p.fingerprint()
        assert root["fractal_mesh_count"] == sum(o.type == "MESH" for o in root.all_objects)
        matrix.append({"preset": name, "seed": seed, **scenes.metrics(root)})
scenes.remove(root, scene.collection)
scenes.clean_data()
io_ops = importlib.import_module(package + ".io_ops")
catalog = io_ops.asset_library(scene)
assets = [o for o in scene.objects if o.asset_data]
assert len(assets) == len(kit.CATALOG) == 56
assert all(len(o.data.polygons) > 5 and o.get("mount_port") for o in assets)
assert len({o.data.name for o in assets}) == len(assets)
assert bpy.ops.preferences.addon_disable(module=package) == {"FINISHED"}
assert bpy.ops.preferences.addon_enable(module=package) == {"FINISHED"}
report = {
    "blender": bpy.app.version_string,
    "package": package,
    "seconds": round(time.perf_counter() - started, 2),
    "matrix": matrix,
    "asset_count": len(assets),
    "glb_bytes": len(data),
    "glb_meshes": len(gltf["meshes"]),
    "passed": ["isolated ZIP installation and enable", "generate and validate",
               "unrelated object survives regeneration and removal", "lighting and flight",
               "GLB export and reimport", "12 preset/seed cases", "asset catalog",
               "disable and enable"],
}
(runtime / "verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print("FRACTAL_RELEASE_VERIFY_PASS", flush=True)
