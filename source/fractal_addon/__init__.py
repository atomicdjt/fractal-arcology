"""FRACTAL Blender extension and pure-Python planning package."""
bl_info = {
    "name": "FRACTAL", "author": "FRACTAL contributors", "version": (0, 1, 0),
    "blender": (5, 2, 0), "location": "View3D > Sidebar > FRACTAL",
    "description": "Seeded arcology design and visualization", "category": "Add Mesh",
}


def register():
    from . import ui
    ui.register()


def unregister():
    from . import ui
    ui.unregister()
