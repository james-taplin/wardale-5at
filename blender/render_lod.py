"""Render LOD0 vs LOD1 from the painting camera at two distances.
  blender -b <lod.blend> -P render_lod.py -- <outdir>"""
import bpy, sys, os
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene
lod1 = [o for o in bpy.data.objects if o.name.endswith('_LOD1')]
base = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.endswith('_LOD1') and o.users_collection[0].name not in ('ground', 'proxies')]
cam = bpy.data.objects['cam_painting']
for dist, tag in ((1.0, 'near'), (2.6, 'far')):
    c0 = Vector((0.2, 1.5, 2.1))
    cam.location = c0 + (Vector((-6.2, 14.5, 1.3)) - c0) * dist
    sc.camera = cam
    for mode in ('lod0', 'lod1'):
        for o in lod1:
            o.hide_render = mode == 'lod0'
        for o in base:
            o.hide_render = mode == 'lod1'
        sc.render.resolution_x, sc.render.resolution_y = 1200, 750
        sc.render.filepath = os.path.join(OUT, 'lod_%s_%s.png' % (tag, mode))
        bpy.ops.render.render(write_still=True)
