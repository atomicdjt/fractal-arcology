"""Generated-only glTF export and standalone Blender asset catalog."""
from pathlib import Path

import bpy
from .config import Config
from .kit import CATALOG
from .scene import SceneBuilder, collection
from .plan import build


def export_glb(context,root,path):
    selection=list(context.selected_objects)
    active=context.view_layer.objects.active
    if context.mode!="OBJECT":
        raise ValueError("Switch to Object Mode before exporting")
    objects=[obj for obj in root.all_objects
             if obj.type=="MESH" and obj.get("fractal_owned") and obj.visible_get(view_layer=context.view_layer)]
    if not objects:
        raise ValueError("No visible FRACTAL meshes in the active view layer")
    for obj in selection:
        obj.select_set(False)
    try:
        for obj in objects:
            obj.select_set(True)
        result=bpy.ops.export_scene.gltf(filepath=str(Path(path).with_suffix(".glb")), export_format="GLB",
                                         use_selection=True, export_cameras=False, export_lights=False)
        if "FINISHED" not in result:
            raise RuntimeError("Blender did not finish GLB export")
    finally:
        for obj in objects:
            obj.select_set(False)
        for obj in selection:
            obj.select_set(True)
        context.view_layer.objects.active=active


def asset_library(scene):
    builder=SceneBuilder(build(Config()))
    parent=collection("FRACTAL Architectural Kit",scene.collection)
    groups={}
    counts={}
    from uuid import NAMESPACE_URL, uuid5
    from mathutils import Vector
    bpy.context.preferences.filepaths.save_version=0
    catalog_lines=["VERSION 1"]
    for key,asset in CATALOG.items():
        if asset.category not in groups:
            groups[asset.category]=collection(asset.category,parent)
            counts[asset.category]=0
            uid=uuid5(NAMESPACE_URL,"fractal.arcology/"+asset.category)
            catalog_lines.append(f"{uid}:{asset.category}:{asset.category}")
        group=groups[asset.category]
        i=counts[asset.category]
        counts[asset.category]+=1
        obj=builder.asset(key,group)
        bpy.context.view_layer.update()
        obj["mount_port"]=asset.mount
        obj["connection_ports"]=asset.sockets
        obj["dimensions_m"]=list(obj.dimensions)
        obj["recipe_key"]=key
        obj.asset_mark()
        obj.asset_data.description=asset.label+" • "+asset.mount+" • "+asset.sockets
        obj.asset_data.author="FRACTAL"
        obj.asset_data.catalog_id=str(uuid5(NAMESPACE_URL,"fractal.arcology/"+asset.category))
        obj.asset_data.tags.new(asset.category)
        obj.location=Vector(((i%6)*15,(list(groups).index(asset.category)*3+i//6)*16,0))
    return "\n".join(catalog_lines)+"\n"
