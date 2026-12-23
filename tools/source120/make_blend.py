"""Create the contributor model from native Unity mesh/transform exports."""
import bpy,sys,json,struct
from pathlib import Path
import numpy as np
from mathutils import Matrix,Quaternion
ap=sys.argv[sys.argv.index('--')+1:];exchange=Path(ap[0]);dest=Path(ap[1]);R=Path(ap[2])
data=json.loads((exchange/'model.json').read_text());C=np.array([[1,0,0],[0,0,1],[0,1,0]],dtype='f4');CM=Matrix(C.tolist())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
cols={}
for name in ['LOD0','LOD1','LOD2','Hierarchy and configuration']:
 c=bpy.data.collections.new(name);scene.collection.children.link(c);cols[name]=c
textures={row['unity_asset']:dest/row['png'] for row in json.loads((dest/'Painting/Texture index.json').read_text())}
mats={}
for row in data['materials']:
 m=bpy.data.materials.new(row['name']);m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF');col=tuple(row['color'][k] for k in 'rgba');m.diffuse_color=col
 bs.inputs['Base Color'].default_value=col;bs.inputs['Metallic'].default_value=row['metallic'];bs.inputs['Roughness'].default_value=max(.04,1-row['smoothness'])
 if row['texture'] in textures:
  tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(textures[row['texture']]),check_existing=True);tex.label='Native albedo source';m.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
 m['unity_material_path']=row['path'];mats[row['path']]=m
meshes={};counts={}
for row in data['meshes']:
 raw=(exchange/row['file']).read_bytes();offset=0
 def integer():
  global offset
  v=struct.unpack_from('<i',raw,offset)[0];offset+=4;return v
 def floats(n):
  global offset
  v=np.frombuffer(raw,dtype='<f4',count=n,offset=offset).copy();offset+=n*4;return v
 nv=integer();v=floats(nv*3).reshape(-1,3);normals=floats(nv*3).reshape(-1,3);nt=integer();tangents=floats(nt*4).reshape(-1,4);uvs=[]
 for _ in range(integer()):
  channel=integer();dimension=integer();vals=floats(nv*4).reshape(-1,4);uvs.append((channel,dimension,vals))
 faces=[];subids=[]
 for sub in range(integer()):
  topo=integer();n=integer();ids=np.frombuffer(raw,dtype='<i4',count=n,offset=offset).copy();offset+=n*4
  assert topo==0,('Unsupported topology',row['name'],topo)
  ff=ids.reshape(-1,3)[:,::-1];faces.extend(ff.tolist());subids.extend([sub]*len(ff))
 assert offset==len(raw)
 me=bpy.data.meshes.new(row['name']);me.from_pydata((v@C.T).tolist(),[],faces);me.update();me['unity_mesh_guid']=row['guid'];me['unity_mesh_path']=row['path'];me['unity_uv_dimensions']=json.dumps({str(a):b for a,b,_ in uvs})
 for channel,dimension,vals in uvs:
  uv=me.uv_layers.new(name='UV'+str(channel));li=np.array([loop.vertex_index for loop in me.loops],dtype='i8');uv.data.foreach_set('uv',vals[li,:2].reshape(-1))
  attr=me.attributes.new('unity_uv'+str(channel)+'_zw','FLOAT_VECTOR','POINT');vec=np.c_[vals[:,2:4],np.zeros(nv)];attr.data.foreach_set('vector',vec.reshape(-1))
 if len(normals)==nv and nv:
  me.normals_split_custom_set_from_vertices((normals@C.T).tolist())
 for poly,sub in zip(me.polygons,subids):poly.material_index=sub;poly.use_smooth=True
 me['unity_submesh_count']=max(subids,default=0)+1;meshes[row['guid']]=me;counts[row['guid']]=dict(vertices=nv,triangles=len(faces))
objects=[];active=[]
for i,row in enumerate(data['nodes']):
 mesh=meshes.get(row['mesh']);ob=bpy.data.objects.new(row['name'],mesh);ob['unity_name']=row['name'];ob['unity_lod']=row['lod'];ob['unity_node_index']=i
 cols['LOD'+str(min(2,row['lod'])) if mesh else 'Hierarchy and configuration'].objects.link(ob)
 if row['parent']>=0:ob.parent=objects[row['parent']]
 q=row['rotation'];rot=CM@Quaternion((q['w'],q['x'],q['y'],q['z'])).to_matrix()@CM
 ob.rotation_mode='QUATERNION';ob.rotation_quaternion=rot.to_quaternion();p=row['position'];s=row['scale'];ob.location=(p['x'],p['z'],p['y']);ob.scale=(s['x'],s['z'],s['y'])
 enabled=row['active'] and (active[row['parent']] if row['parent']>=0 else True);active.append(enabled)
 if mesh:
  while len(mesh.materials)<len(row['materials']):mesh.materials.append(None)
  for j,key in enumerate(row['materials']):
   if key in mats:ob.material_slots[j].link='OBJECT';ob.material_slots[j].material=mats[key]
  ob.hide_viewport=not(enabled and row['render']);ob.hide_render=ob.hide_viewport
 else:ob.empty_display_size=.015;ob.hide_set(True)
 objects.append(ob)
cols['LOD1'].hide_viewport=True;cols['LOD1'].hide_render=True;cols['LOD2'].hide_viewport=True;cols['LOD2'].hide_render=True
scene['source_version']='Wardale 5AT 1.2';scene['notes']='Exact native mesh hierarchy. Unity remains authoritative for shaders controls physics and animation. Extra UV selector coordinates are retained as named vertex attributes.'
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  area.spaces.active.region_3d.view_distance=22;area.spaces.active.region_3d.view_location=(0,-3,1.8);area.spaces.active.clip_start=.001;area.spaces.active.clip_end=1000
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(dest/'Model/Wardale 5AT 1.2.blend'))
(dest/'Model/Model inventory.json').write_text(json.dumps(dict(nodes=len(objects),meshes=counts,material_count=len(mats),axes='metres X right Y forward Z up',native_source='Wardale 5AT 1.2'),indent=2),encoding='utf-8')
print('SOURCE BLEND SAVED',len(objects),'objects',len(meshes),'meshes')
# Preserve the original authored animation rig as a separate, explicitly older reference.
bpy.ops.wm.open_mainfile(filepath=str(R/'renders/textured_current/5AT_running_gear.blend'))
for image in bpy.data.images:
 if image.source=='FILE' and not image.packed_file:
  try:image.pack()
  except Exception:pass
bpy.ops.wm.save_as_mainfile(filepath=str(dest/'Model/Original running gear rig.blend'))
