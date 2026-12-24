"""Blender lighting, camera composition and a keyed courtyard flight."""
from math import atan2, cos, radians, sin, tau
import bpy
from mathutils import Vector

from .scene import OWNER, collection

LIGHTS = {
    "DAY": ((.73,.84,1.), .62, (1.,.89,.72), 2.8, 52, -42, 4),
    "GOLDEN": ((.68,.77,.92), .53, (1.,.61,.34), 4.3, 20, -58, 4),
    "CLOUD": ((.76,.85,1.), .75, (.83,.9,1.), .85, 49, -42, 28),
    "NIGHT": ((.12,.21,.43), .23, (.43,.56,1.), .36, 34, 45, 10),
    "BLUE": ((.29,.45,.79), .46, (.66,.74,1.), .52, 14, -29, 13),
}


def aim(obj, at):
    obj.rotation_euler=(Vector(at)-obj.location).to_track_quat("-Z","Y").to_euler()


def camera(col,name,location,target,lens):
    data=bpy.data.cameras.new(name)
    data[OWNER]=True
    data.lens=lens
    data.clip_end=3500
    data.clip_start=.12
    obj=bpy.data.objects.new(name,data)
    obj[OWNER]=True
    col.objects.link(obj)
    obj.location=location
    aim(obj,target)
    return obj


def cameras(root,plan):
    prior=next((c for c in root.children if c.get("fractal_cameras")),None)
    if prior:
        return {o.get("fractal_role"):o for o in prior.objects}
    col=collection("Cameras",root)
    col["fractal_cameras"]=True
    d=plan.districts[0]
    mid=sum(v.x for v in plan.districts)/len(plan.districts)
    end=max(v.y for v in plan.districts)
    width=max(v.x for v in plan.districts)-min(v.x for v in plan.districts)+d.radius*2
    r=d.radius
    high=max(t.top for t in plan.towers)
    low=[l for l in plan.links if l.level==24 and not l.covered] or list(plan.links)
    link=min(low,key=lambda l:(l.start[1]+l.end[1])/2)
    a,b=Vector((*link.start,link.level)),Vector((*link.end,link.level))
    foot=a.lerp(b,.30)
    host=plan.towers[link.a]
    public=plan.districts[host.district]
    inward=Vector((public.x,public.y,39))
    promenade_target=b.lerp(inward,.57)+Vector((0,0,1.9))
    shots = {
        "Estuary": ((d.x-r*.33,d.y-r*2.45,high*.7),(mid+r*.03,d.y+r*.45+end*.18,high*.48),30 if width<145 else 25),
        "Aerial": ((mid-width*.63,d.y-width*.68,high+width*.37),(mid,end*.32,high*.33),35),
        "Promenade": (foot+Vector((0,0,1.74)),promenade_target,21),
        "Courtyard": ((d.x+r*.35,d.y-r*.75,36),(d.x-r*.06,d.y+r*.49,30),23),
        "Conservatory": ((d.x+r*.32,d.y-r*.24,32),(d.x-r*.13,d.y+r*.12,26),33),
    }
    rail_district=next((v for v in plan.districts if v.rail),None)
    if rail_district:
        v=rail_district
        tower=min((t for t in plan.towers if t.district==v.id),key=lambda t:t.y)
        az=atan2(tower.y-v.y,tower.x-v.x)
        radius=v.radius*.56
        along=az+1.6
        train=az+.88
        shots["Transit"]=((v.x+(radius+9)*cos(along),v.y+(radius+9)*sin(along),23.5),
                          (v.x+radius*cos(train),v.y+radius*sin(train),19.7),24)
    results={}
    for role,(p,q,lens) in shots.items():
        obj=camera(col,"FRACTAL · "+role,p,q,lens)
        obj["fractal_role"]=role
        results[role]=obj
    return results


def flight(scene,root,plan):
    col=next(c for c in root.children if c.get("fractal_cameras"))
    d=plan.districts[0]
    existing=next((o for o in col.objects if o.get("fractal_role")=="Flight"),None)
    obj=existing or camera(col,"FRACTAL · Courtyard Flight",(d.x,d.y,46),(d.x,d.y+8,32),24)
    obj["fractal_role"]="Flight"
    obj.animation_data_clear()
    # Stay inside the tower setback and above the public bridge canopy.
    last_rotation=None
    for i in range(25):
        u=i/24
        a=-1.92+u*1.56
        r=d.radius*(.37+.11*sin(u*tau*.5))
        obj.location=(d.x+r*cos(a),d.y+r*sin(a),53+28*u)
        target=Vector((d.x+d.radius*.10,d.y+d.radius*.59,37+22*u))
        rotation=(target-obj.location).to_track_quat("-Z","Y").to_euler("XYZ",last_rotation) if last_rotation else (target-obj.location).to_track_quat("-Z","Y").to_euler()
        obj.rotation_euler=rotation
        last_rotation=rotation.copy()
        frame=1+10*i
        obj.keyframe_insert(data_path="location",frame=frame)
        obj.keyframe_insert(data_path="rotation_euler",frame=frame)
    scene.frame_start,scene.frame_end=1,241
    scene.camera=obj
    scene.frame_set(1)
    return obj


def light(scene,root,config):
    from .scene import clean_data, remove, TAG
    for child in list(root.children):
        if child.get("fractal_lighting"):
            child[TAG]=True
            remove(child)
    col=collection("Lighting",root)
    col["fractal_lighting"]=True
    color, strength, sun_color, power, elevation, azimuth, angle=LIGHTS[config.light]
    sky=bpy.data.worlds.new("FRACTAL · "+config.light.capitalize())
    sky[OWNER]=True
    sky.use_nodes=True
    sky.color=color
    sky.mist_settings.start=35
    sky.mist_settings.depth=max(90,510-270*config.atmosphere)
    nodes,links=sky.node_tree.nodes,sky.node_tree.links
    bg=nodes.get("Background")
    bg.inputs["Strength"].default_value=strength
    direction=nodes.new("ShaderNodeTexCoord")
    split=nodes.new("ShaderNodeSeparateXYZ")
    ramp=nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.02
    horizon=tuple(min(1,v*(.88+.28*config.atmosphere)+.10) for v in color)
    ramp.color_ramp.elements[0].color=(*horizon,1)
    ramp.color_ramp.elements[1].position=.65
    ramp.color_ramp.elements[1].color=(color[0]*.38,color[1]*.60,color[2]*.92,1)
    links.new(direction.outputs["Normal"],split.inputs[0])
    links.new(split.outputs["Z"],ramp.inputs[0])
    links.new(ramp.outputs["Color"],bg.inputs["Color"])
    if config.light in ("DAY","GOLDEN","CLOUD"):
        physical=nodes.new("ShaderNodeTexSky")
        physical.sky_type="MULTIPLE_SCATTERING"
        physical.sun_disc=False
        physical.sun_elevation=radians(elevation)
        physical.sun_rotation=radians(azimuth)
        physical.air_density=1.
        physical.aerosol_density={"CLOUD":1.6,"GOLDEN":1.25,"DAY":.63}[config.light]
        physical.ozone_density=1.
        noise=nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value=9
        noise.inputs["Detail"].default_value=4
        noise.inputs["Roughness"].default_value=.58
        stretch=nodes.new("ShaderNodeVectorMath")
        stretch.operation="MULTIPLY"
        stretch.inputs[1].default_value=(1.,1.,2.4)
        links.new(direction.outputs["Normal"],stretch.inputs[0])
        links.new(stretch.outputs[0],noise.inputs["Vector"])
        clouds=nodes.new("ShaderNodeValToRGB")
        clouds.color_ramp.elements[0].position=.49 if config.light!="CLOUD" else .37
        clouds.color_ramp.elements[1].position=.73
        links.new(noise.outputs["Fac"],clouds.inputs[0])
        blend=nodes.new("ShaderNodeMixRGB")
        links.new(clouds.outputs[0],blend.inputs[0])
        links.new(physical.outputs[0],blend.inputs[1])
        blend.inputs[2].default_value=(1.54,1.57,1.60,1) if config.light!="GOLDEN" else (1.55,1.08,.78,1)
        links.new(blend.outputs[0],bg.inputs["Color"])
        bg.inputs["Strength"].default_value=.205 if config.light=="GOLDEN" else .35
    scene.world=sky
    data=bpy.data.lights.new("FRACTAL · Sun","SUN")
    data[OWNER]=True
    data.energy=power
    data.angle=radians(angle)
    data.color=sun_color
    sun=bpy.data.objects.new("FRACTAL · Sun",data)
    sun[OWNER]=True
    col.objects.link(sun)
    e,a=radians(elevation),radians(azimuth)
    sun.location=(cos(e)*cos(a)*100,cos(e)*sin(a)*100,sin(e)*100)
    aim(sun,(0,0,0))
    clean_data()


def render_settings(scene,config):
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples={"PREVIEW":6,"STANDARD":18,"CINEMATIC":44}[config.tier]
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=7
    scene.cycles.transmission_bounces=5
    scene.render.resolution_x,scene.render.resolution_y={
        "PREVIEW":(720,405),"STANDARD":(1280,720),"CINEMATIC":(1600,900)}[config.tier]
    scene.render.resolution_percentage=100
    scene.render.film_transparent=False
    scene.render.image_settings.file_format="PNG"
    scene.view_settings.view_transform="AgX"

