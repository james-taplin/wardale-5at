"""Focused, repeatable front-end review of the saved authoring mesh."""
import bpy, sys, os
from mathutils import Vector

out = sys.argv[sys.argv.index('--')+1]
os.makedirs(out,exist_ok=True)
sc=bpy.context.scene
sc.frame_set(0)
sc.render.engine='BLENDER_EEVEE'
sc.render.resolution_percentage=100
sc.render.resolution_x,sc.render.resolution_y=1440,1100
sc.render.image_settings.file_format='PNG'
for name,pos,target,scale in (
    ('front_three_quarter',(-5.3,11.8,3.1),(0,5.2,1.95),5.8),
    ('front_elevation',(0,15,2.0),(0,6.2,2.0),4.3),
    ('front_steps',(-4.6,8.5,2.25),(-1.0,6.0,1.35),2.45),
    ('front_well',(-2.7,9.6,3.5),(0,6.4,1.85),3.1),
):
    data=bpy.data.cameras.new(name)
    cam=bpy.data.objects.new(name,data)
    sc.collection.objects.link(cam)
    cam.location=pos
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    data.type='ORTHO';data.ortho_scale=scale;data.clip_start=.05
    sc.camera=cam
    sc.render.filepath=os.path.join(out,name+'.png')
    bpy.ops.render.render(write_still=True)
