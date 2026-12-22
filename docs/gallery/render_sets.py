"""按场景工程里的现有机位渲灰模图。只读工程，不保存。

blender -b --factory-startup --disable-autoexec SET07.blend -P docs/gallery/render_sets.py -- 素材根目录/渲染
"""
import os
import sys

import bpy

out = sys.argv[sys.argv.index("--") + 1]
base = os.path.basename(bpy.data.filepath)[:-6]
for scene in bpy.data.scenes:
    bpy.context.window.scene = scene
    r = scene.render
    r.engine = "BLENDER_WORKBENCH"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
    r.image_settings.file_format = "PNG"
    r.use_compositing = r.use_sequencer = False
    s = scene.display.shading
    s.light, s.color_type, s.single_color = "STUDIO", "SINGLE", (.78, .78, .76)
    s.background_type, s.background_color = "VIEWPORT", (.42, .45, .5)
    s.show_cavity, s.cavity_type, s.show_shadows = True, "BOTH", True
    for cam in [o for o in scene.objects if o.type == "CAMERA"]:
        scene.camera = cam
        r.filepath = os.path.join(out, f"{base}__{scene.name}__{cam.name}.png".replace(" ", "_"))
        bpy.ops.render.render(write_still=True)
