"""Native viewport controls and file actions."""
from dataclasses import fields
from pathlib import Path
from secrets import randbelow

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty

from .cinema import cameras, flight, light, render_settings
from .config import CHOICES, LIMITS, Config, preset
from .io_ops import export_glb
from .plan import build, validate
from .scene import clean_data, generate, metrics, rebuild_district, remove, roots

GROUPS = (
    ("Layout", "seed preset span districts density height vertical horizontal complexity variation depth"),
    ("Infrastructure", "bridges transit elevators pedestrian supports courtyards"),
    ("Environment", "vegetation gardens palette weathering light atmosphere details interiors"),
    ("Performance", "tier sharing foliage budget"),
)
LABELS = {
    "span":"District Width (m)", "density":"Building Density", "height":"Maximum Core Height (m)",
    "vertical":"Vertical Expansion", "horizontal":"Horizontal Expansion", "complexity":"Architectural Complexity",
    "variation":"Module Variation", "depth":"Expansion Depth", "bridges":"Skybridge Frequency",
    "transit":"Transit Density", "elevators":"Express Elevator Frequency", "pedestrian":"Pedestrian Links",
    "supports":"Support Density", "courtyards":"Courtyard Size", "vegetation":"Vegetation Density",
    "gardens":"Garden Frequency", "light":"Time of Day", "details":"Environmental Detail",
    "tier":"Quality Tier", "sharing":"Share Mesh Data", "foliage":"Vegetation Complexity", "budget":"Object Budget",
}


def config_of(settings):
    return Config(**{f.name:getattr(settings,f.name) for f in fields(Config)}).checked()


def set_config(settings, config):
    settings["_updating"]=True
    try:
        for field in fields(Config):
            setattr(settings,field.name,getattr(config,field.name))
    finally:
        del settings["_updating"]


def choose_preset(settings,context):
    if not settings.get("_updating"):
        set_config(settings,preset(settings.preset,settings.seed))


def editor(field):
    key=field.name
    args=dict(name=LABELS.get(key,key.replace("_"," ").title()),default=field.default)
    if key in CHOICES:
        if key=="preset":
            args["update"]=choose_preset
        return EnumProperty(items=[(k,v,v) for k,v in CHOICES[key].items()],**args)
    if key in LIMITS:
        args["min"],args["max"]=LIMITS[key]
    return {bool:BoolProperty,int:IntProperty,float:FloatProperty}[field.type](**args)


class FRACTAL_Settings(bpy.types.PropertyGroup):
    __annotations__={field.name:editor(field) for field in fields(Config)}


def active_plan(scene):
    existing=roots(scene)
    if not existing:
        raise ValueError("Generate a FRACTAL environment first")
    root=existing[0]
    plan=build(Config.decode(root["fractal_config"]))
    if root["fractal_fingerprint"]!=plan.fingerprint():
        raise ValueError("Saved generation differs from the current engine. Regenerate to update.")
    return root,plan


class FRACTAL_OT_generate(bpy.types.Operator):
    bl_idname="fractal.generate"
    bl_label="Generate / Regenerate Environment"
    bl_options={"REGISTER","UNDO"}

    def execute(self,context):
        wm=context.window_manager
        wm.progress_begin(0,100)
        try:
            root,plan=generate(context.scene, config_of(context.scene.fractal_settings), wm.progress_update)
            first=cameras(root,plan)
            context.scene.camera=first["Estuary"]
            self.report({"INFO"},f"Generated {len(plan.towers)} towers in {len(plan.districts)} districts")
            return {"FINISHED"}
        except (ValueError,RuntimeError) as error:
            self.report({"ERROR"},str(error))
            return {"CANCELLED"}
        finally:
            wm.progress_end()


class FRACTAL_OT_seed(bpy.types.Operator):
    bl_idname="fractal.seed"
    bl_label="New Random Seed"
    bl_options={"UNDO"}

    def execute(self,context):
        context.scene.fractal_settings.seed=randbelow(2**31)
        return {"FINISHED"}


class FRACTAL_OT_tools(bpy.types.Operator):
    bl_idname="fractal.tools"
    bl_label="FRACTAL Operations"
    bl_options={"REGISTER","UNDO"}

    action: EnumProperty(items=[(a,a.title(),a.title()) for a in
                                ("VALIDATE","REPAIR","DISTRICT","CAMERAS","LIGHTING","FLIGHT","REMOVE")])

    def invoke(self,context,event):
        if self.action in ("REMOVE","REPAIR","DISTRICT"):
            return context.window_manager.invoke_confirm(self,event)
        return self.execute(context)

    def execute(self,context):
        scene=context.scene
        try:
            if self.action=="REMOVE":
                for root in roots(scene):
                    if root.users==1:
                        remove(root,scene.collection)
                    else:
                        scene.collection.children.unlink(root)
                if scene.world and scene.world.get("fractal_owned"):
                    scene.world=None
                clean_data()
                return {"FINISHED"}
            root,plan=active_plan(scene)
            if self.action=="VALIDATE":
                issues=validate(plan)
                actual=sum(o.type=="MESH" and o.get("fractal_owned",False) for o in root.all_objects)
                expected=int(root.get("fractal_mesh_count",actual))
                if actual != expected:
                    issues.append(f"Mesh count changed from {expected} to {actual}")
                if issues:
                    raise ValueError("; ".join(issues))
                self.report({"INFO"},f"Plan valid. {len(plan.links)} skybridges, {metrics(root)['mesh_objects']:,} meshes")
            elif self.action=="REPAIR":
                replacement,rebuilt=generate(scene,plan.config)
                scene.camera=cameras(replacement,rebuilt)["Estuary"]
            elif self.action=="DISTRICT":
                rebuild_district(scene,root,plan,context.active_object)
            elif self.action=="CAMERAS":
                scene.camera=cameras(root,plan)["Estuary"]
            elif self.action=="LIGHTING":
                config=config_of(scene.fractal_settings)
                light(scene,root,config)
                render_settings(scene,config)
            elif self.action=="FLIGHT":
                cameras(root,plan)
                flight(scene,root,plan)
            return {"FINISHED"}
        except (ValueError,RuntimeError) as error:
            self.report({"ERROR"},str(error))
            return {"CANCELLED"}


class FRACTAL_OT_file(bpy.types.Operator):
    bl_idname="fractal.file"
    bl_label="Configuration and Export"
    filepath: StringProperty(subtype="FILE_PATH")
    filter_glob: StringProperty(default="*.json;*.glb",options={"HIDDEN"})
    action: EnumProperty(items=[(a,a.title(),a.title()) for a in ("SAVE","LOAD","EXPORT")])

    def invoke(self,context,event):
        self.filepath={"SAVE":"fractal.json","LOAD":"","EXPORT":"fractal.glb"}[self.action]
        self.filter_glob="*.glb" if self.action=="EXPORT" else "*.json"
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self,context):
        settings=context.scene.fractal_settings
        try:
            path=Path(self.filepath)
            if self.action=="LOAD":
                set_config(settings,Config.decode(path.read_text(encoding="utf-8")))
            elif self.action=="SAVE":
                config_of(settings).save(path.with_suffix(".json"))
            else:
                root,_=active_plan(context.scene)
                export_glb(context,root,path)
            return {"FINISHED"}
        except (OSError,ValueError,RuntimeError) as error:
            self.report({"ERROR"},str(error))
            return {"CANCELLED"}


class FRACTAL_PT_main(bpy.types.Panel):
    bl_label="FRACTAL"
    bl_idname="FRACTAL_PT_main"
    bl_space_type="VIEW_3D"
    bl_region_type="UI"
    bl_category="FRACTAL"

    def draw(self,context):
        layout=self.layout
        settings=context.scene.fractal_settings
        layout.operator("fractal.generate",icon="MOD_BUILD")
        layout.operator("fractal.seed",icon="FILE_REFRESH")
        for title,names in GROUPS:
            header,body=layout.panel("fractal_"+title,default_closed=title!="Layout")
            header.label(text=title)
            if body:
                for name in names.split():
                    body.prop(settings,name)
        header,body=layout.panel("fractal_operations")
        header.label(text="Scene Operations")
        if body:
            for action,label in (
                    ("VALIDATE","Validate Environment"),("REPAIR","Rebuild from Saved Settings"),
                    ("DISTRICT","Rebuild Selected District"),("CAMERAS","Set Establishing Camera"),("LIGHTING","Apply Lighting and Render Settings"),
                    ("FLIGHT","Create Cinematic Fly-through"),("REMOVE","Remove Generated Environment")):
                body.operator("fractal.tools",text=label).action=action
        header,body=layout.panel("fractal_files")
        header.label(text="Files")
        if body:
            for action,label in (("SAVE","Save Configuration"),("LOAD","Load Configuration"),
                                 ("EXPORT","Export Visible FRACTAL Geometry (.glb)")):
                body.operator("fractal.file",text=label).action=action


CLASSES=(FRACTAL_Settings,FRACTAL_OT_generate,FRACTAL_OT_seed,FRACTAL_OT_tools,FRACTAL_OT_file,FRACTAL_PT_main)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.fractal_settings=bpy.props.PointerProperty(type=FRACTAL_Settings)


def unregister():
    del bpy.types.Scene.fractal_settings
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
