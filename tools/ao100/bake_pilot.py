"""Blender disposable geometry-only pilot bake; no production scene changes."""
import bpy,json,sys,time
from pathlib import Path
import numpy as np
from mathutils import Matrix
R=Path(r'B:\GitHub repo\ccl_5AT');P=R/'reference/cp100_geometry_ao';D=P/'pilot';inv=json.loads((P/'geometry-inventory.json').read_text());charts=json.loads((D/'charts.json').read_text());N=2048
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=64;scene.render.bake.use_clear=False;scene.render.bake.margin=8;scene.view_settings.view_transform='Raw'
C=np.array([[1,0,0],[0,0,1],[0,1,0]],float)
targets={r['renderer_id']:r for r in charts['rows']};objs=[]
image=bpy.data.images.new('5AT_AO_pilot',width=N,height=N,alpha=False,float_buffer=True);image.colorspace_settings.name='Non-Color';image.generated_color=(1,1,1,1);image.pixels.foreach_set(np.ones(N*N*4,dtype=np.float32));image.update()
def mat(local):
 m=bpy.data.materials.new('rigid_self' if local else 'fixed_assembly');m.use_nodes=True;n=m.node_tree.nodes;n.clear();ao=n.new('ShaderNodeAmbientOcclusion');ao.samples=64;ao.only_local=local;ao.inputs['Distance'].default_value=.35 if local else .65
 em=n.new('ShaderNodeEmission');out=n.new('ShaderNodeOutputMaterial');m.node_tree.links.new(ao.outputs['Color'],em.inputs['Color']);m.node_tree.links.new(em.outputs['Emission'],out.inputs['Surface']);tex=n.new('ShaderNodeTexImage');tex.image=image;n.active=tex;return m
fixedmat=mat(False);selfmat=mat(True)
for r in inv['renderers']:
 if r['lod']!=0 or r['vehicle']!='engine':continue
 target=r['renderer_id'] in targets
 if not target and r['bake_mode']!='fixed':continue
 z=np.load(inv['meshes'][str(r['mesh_id'])]['file']);v=z['vertices'];tri=z['triangles'];mx=np.asarray(r['matrix']);v=(v@mx[:3,:3].T+mx[:3,3])@C.T
 reverse=np.linalg.det(C@mx[:3,:3])<0
 if reverse:tri=tri[:,[0,2,1]]
 me=bpy.data.meshes.new(str(r['renderer_id']));me.from_pydata(v.tolist(),[],tri.tolist());me.update();o=bpy.data.objects.new(me.name,me);scene.collection.objects.link(o)
 # Respect source split normals rather than baking a newly smoothed shell.
 norms=z['normals']@np.linalg.inv(mx[:3,:3])@C.T;norms/=np.maximum(np.linalg.norm(norms,axis=1)[:,None],1e-20)
 for poly in me.polygons:poly.use_smooth=True
 me.normals_split_custom_set(norms[tri].reshape(-1,3).tolist())
 me.materials.append(selfmat if r['bake_mode']=='rigid' else fixedmat)
 if target:
  proposal=np.load(targets[r['renderer_id']]['proposal']);uv=proposal['ao_uv'][proposal['newtriangles']]
  if reverse:uv=uv[:,[0,2,1]]
  layer=me.uv_layers.new(name='GeometryAO');layer.data.foreach_set('uv',uv.reshape(-1))
 objs.append((o,r,target))
t=time.time()
for obj,r,target in objs:
 if not target:continue
 for other,rr,tt in objs:
  visible=(rr['bake_mode']=='fixed') if r['bake_mode']=='fixed' else rr['rigid_group']==r['rigid_group']
  other.hide_render=not visible;other.hide_set(not visible);other.select_set(False)
 obj.hide_render=False;obj.hide_set(False);obj.select_set(True);bpy.context.view_layer.objects.active=obj
 print('BAKE',r['path'],flush=True);bpy.ops.object.bake(type='EMIT');obj.select_set(False)
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB';scene.render.image_settings.color_depth='16';image.save_render(str(D/'geometry_ao_linear.png'),scene=scene)
(D/'bake.json').write_text(json.dumps(dict(status='baked_requires_coverage_gpu_and_visual',size=N,samples=64,margin=8,radius_fixed_m=.65,radius_rigid_m=.35,elapsed_seconds=time.time()-t,targets=[r['path'] for o,r,target in objs if target],fixed_environment=[r['path'] for o,r,target in objs if r['bake_mode']=='fixed'],excluded_moving_neighbours=True,linear_output=True),indent=2))
print('PILOT_BAKED',time.time()-t,flush=True)
