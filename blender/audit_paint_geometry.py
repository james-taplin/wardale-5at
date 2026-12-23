"""Compare the UV derivative to the canonical geometry and emit true UV triangles."""
import bpy,sys,json,hashlib,struct,math
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--')+1])
def signature(o):
    h=hashlib.sha256()
    for v in o.data.vertices:h.update(struct.pack('<3f',*v.co))
    for p in o.data.polygons:h.update(struct.pack('<I',len(p.vertices)));h.update(struct.pack('<'+'I'*len(p.vertices),*p.vertices))
    for row in o.matrix_local:h.update(struct.pack('<4f',*row))
    return h.hexdigest()
bpy.context.scene.frame_set(1050)
# Existing instrument_meshes.py calibration, predating this UV change.
bpy.data.objects['needle_battery_volts'].rotation_euler.y=math.radians(60)
bpy.context.view_layer.update()
source={o.name:signature(o) for o in bpy.data.objects if o.type=='MESH'}
bpy.ops.wm.open_mainfile(filepath=str(root/'renders/textured_current/5AT_running_gear.blend'))
bpy.context.scene.frame_set(1050)
changed=[name for name,value in source.items() if name not in bpy.data.objects or signature(bpy.data.objects[name])!=value]
triangles={g:[] for g in ('engine','tender','cab')}
for ob in bpy.data.objects:
    if ob.type!='MESH':continue
    mesh=ob.data;mesh.calc_loop_triangles()
    for tri in mesh.loop_triangles:
        name=mesh.materials[tri.material_index].name
        group=next((g for g in triangles if name=='5AT_'+g+'_surface'),None)
        if group:triangles[group].append({'object':ob.name,'uv':[[float(v) for v in mesh.uv_layers.active.data[i].uv] for i in tri.loops]})
(root/'renders/textured_current/paint_triangles.json').write_text(json.dumps(triangles,separators=(',',':')))
report={'canonical_meshes':len(source),'inherited_transform_calibration':'battery voltmeter needle Y=60 degrees, existing instrument_meshes.py',
        'geometry_or_transform_changes':changed,'uv_triangles':{g:len(t) for g,t in triangles.items()}}
(root/'renders/textured_current/paint_geometry_audit.json').write_text(json.dumps(report,indent=2))
print(report)
if changed:raise RuntimeError('Unexpected geometry change during UV preparation')
