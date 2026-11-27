#!/usr/bin/env python3
"""OIDN-denoise a finished render in its own tiny Blender process.

The full scene no longer fits in RAM together with the denoiser, so the renders are
written raw and cleaned up here (only the 1440x900 image is in memory).

Usage: blender --background --python denoise_png.py -- <image.png> [samples_hint]
"""
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if not argv:
    raise SystemExit("usage: ... -- <image.png>")

path = argv[0]

scene = bpy.context.scene
scene.use_nodes = True
tree = scene.node_tree
tree.nodes.clear()

img = bpy.data.images.load(path)
src = tree.nodes.new("CompositorNodeImage")
src.image = img
src.frame_duration = 1
den = tree.nodes.new("CompositorNodeDenoise")
den.use_hdr = False
out = tree.nodes.new("CompositorNodeComposite")
tree.links.new(src.outputs["Image"], den.inputs["Image"])
tree.links.new(den.outputs["Image"], out.inputs["Image"])

scene.render.resolution_x = img.size[0]
scene.render.resolution_y = img.size[1]
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = path
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
bpy.ops.render.render(write_still=True)
print("DENOISED", path)
