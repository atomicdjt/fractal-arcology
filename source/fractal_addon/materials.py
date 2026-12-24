"""Embedded PBR materials. Noise is evaluated at world scale."""
import bpy

PALETTES = {
    "PORCELAIN": ((.68,.64,.55), (.56,.59,.59),(.78,.72,.59)),
    "FOUNDRY": ((.46,.31,.19), (.24,.27,.29),(.52,.22,.09)),
    "BASALT": ((.29,.33,.35), (.35,.37,.37),(.49,.45,.35)),
}


def materials(config):
    panel, concrete, trim = PALETTES[config.palette]
    definitions = {
        "panel": (panel,.25,.08), "concrete": (concrete,.58,.03), "trim": (trim,.30,.42),
        "alloy": ((.045,.066,.077),.31,.7), "alu": ((.45,.50,.52),.26,.77),
        "rubber": ((.025,.037,.042),.78,0), "paving": ((.26,.27,.24),.40,.16),
        "glass": ((.31,.49,.52),.19,.16), "glaze": ((.065,.18,.23),.24,.50),
        "solar": ((.023,.065,.146),.22,.58),
        "amber": ((1,.51,.14),.30,.12), "white": ((1,.82,.54),.22,.03),
        "signal": ((.13,.66,1),.27,.14), "ochre": ((.93,.38,.045),.40,.23),
        "earth": ((.09,.095,.05),.88,0), "bark": ((.14,.082,.045),.88,0),
        "leaf": ((.13,.30,.038),.57,0), "sage": ((.286,.39,.098),.63,0),
        "pine": ((.041,.18,.076),.53,0), "petal": ((.59,.17,.24),.52,0),
        "water": ((.019,.22,.26),.18,.24), "falls": ((.37,.70,.74),.26,.20),
        "stone": ((.19,.23,.205),.80,0), "floor": ((.47,.36,.24),.46,.06),
    }
    result = {}
    for key,(color,rough,metal) in definitions.items():
        mat = bpy.data.materials.new("FRACTAL • "+key.capitalize())
        mat["fractal_owned"] = True
        mat.diffuse_color = (*color,1)
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bs = nodes.get("Principled BSDF")
        bs.inputs["Base Color"].default_value = (*color,1)
        bs.inputs["Roughness"].default_value = rough
        bs.inputs["Metallic"].default_value = metal
        if key in ("glass","water","falls"):
            bs.inputs["Transmission Weight"].default_value = {"glass":.88,"water":.36,"falls":.18}[key]
            bs.inputs["IOR"].default_value = 1.42 if key=="glass" else 1.333
            bs.inputs["Coat Weight"].default_value = .23
        if key in ("amber","white","signal","falls"):
            bs.inputs["Emission Color"].default_value = (*color,1)
            bs.inputs["Emission Strength"].default_value = {"amber":2.8,"white":4.7,"signal":3.5,"falls":.08}[key]
        if key in ("panel","concrete","paving","leaf","pine","sage","petal","stone","water","falls","bark"):
            coords = nodes.new("ShaderNodeTexCoord")
            noise = nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = {"water":1.0,"falls":2.5,"stone":.58}.get(key,4.5)
            noise.inputs["Detail"].default_value = 3
            links.new(coords.outputs["Object"],noise.inputs["Vector"])
            ramp = nodes.new("ShaderNodeValToRGB")
            amount = .45 if key in ("leaf","pine","sage","petal","stone") else .085+.32*config.weathering
            ramp.color_ramp.elements[0].position = .20
            ramp.color_ramp.elements[1].position = .80
            ramp.color_ramp.elements[0].color = (*(v*(1-amount) for v in color),1)
            ramp.color_ramp.elements[1].color = (*(min(1,v*(1+amount*.55)) for v in color),1)
            links.new(noise.outputs["Fac"],ramp.inputs["Fac"])
            links.new(ramp.outputs["Color"],bs.inputs["Base Color"])
            bump = nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = .35
            bump.inputs["Distance"].default_value = .12 if key in ("stone","water","falls") else .035
            links.new(noise.outputs["Fac"],bump.inputs["Height"])
            links.new(bump.outputs["Normal"],bs.inputs["Normal"])
        result[key] = mat
    return result
