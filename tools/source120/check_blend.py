import bpy,sys,json,importlib.util,struct
from pathlib import Path
F=Path('B:/GitHub repo/ccl_5AT/source-release-1.2/Wardale 5AT Source 1.2');W=Path('B:/GitHub repo/ccl_5AT/work/source-1.2')
bpy.ops.wm.open_mainfile(filepath=str(F/'Model/Wardale 5AT 1.2.blend'))
assert sum(o.type=='MESH' for o in bpy.data.objects)>600
assert all(image.packed_file for image in bpy.data.images if image.source=='FILE')
candidate=next(o for o in bpy.data.objects if o.type=='MESH' and o.data.get('unity_mesh_guid') and o.get('unity_lod')==0 and o.data.get('unity_uv_dimensions') and json.loads(o.data['unity_uv_dimensions']).get('2')==3 and len(o.data.polygons)>4)
for o in bpy.context.view_layer.objects:o.select_set(False)
candidate.hide_set(False);candidate.hide_viewport=False;candidate.select_set(True);bpy.context.view_layer.objects.active=candidate
spec=importlib.util.spec_from_file_location('mesh_edits',str(F/'Model/export_mesh_edits.py'));module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);out=module.export_selected(W/'blender-roundtrip2')
raw=(out/(candidate.data['unity_mesh_guid']+'.bin')).read_bytes();pos=0
def integer():
 global pos
 v=struct.unpack_from('<i',raw,pos)[0];pos+=4;return v
n=integer();pos+=n*3*4*2;nt=integer();pos+=nt*4*4;channels={}
for _ in range(integer()):
 channel=integer();dimension=integer();values=[struct.unpack_from('<4f',raw,pos+i*16) for i in range(n)];pos+=n*16;channels[channel]=dict(dimension=dimension,selectors=sorted(set(v[2] for v in values)))
assert channels[2]['dimension']==3 and channels[2]['selectors']==[1.0],channels
(W/'blender-check.json').write_text(json.dumps(dict(status='passed',objects=len(bpy.data.objects),meshes=len(bpy.data.meshes),packed_images=len(bpy.data.images),exchange_test_mesh=candidate.name,uv_channels=channels),indent=2),encoding='utf-8')
print('BLENDER SOURCE CHECK PASSED',candidate.name,channels)
