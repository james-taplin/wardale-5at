"""Disposable native-geometry AO: explicit receiver and occluder membership.

One object per fixed assembly/rigid context. AO only_local=True prevents other
objects from casting a baked shadow. Nonreceiver faces are still occluders,
but have collapsed off-image UVs. Each LOD/vehicle is assembled separately.
"""
import bpy,json,sys,time,argparse,hashlib
from pathlib import Path
import numpy as np
R=Path(r'B:\GitHub repo\ccl_5AT');P=R/'reference/cp129_polish/ao_clearance_v2';D=P/'full'
ap=argparse.ArgumentParser();ap.add_argument('--region');args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
inv=json.loads((P/'geometry-inventory.json').read_text());regions=json.loads((D/'regions.json').read_text())['regions'];C=np.array([[1,0,0],[0,0,1],[0,1,0]],float)
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=64;scene.cycles.device='CPU';scene.render.bake.use_clear=False;scene.view_settings.view_transform='Raw'
devices=[]
try:
 pref=bpy.context.preferences.addons['cycles'].preferences
 for kind in ['OPTIX','CUDA']:
  try:
   pref.compute_device_type=kind;pref.get_devices();gpu=[d for d in pref.devices if d.type==kind]
   if gpu:
    for device in pref.devices:device.use=device in gpu
    scene.cycles.device='GPU';devices=[dict(name=d.name,type=d.type) for d in gpu];break
  except Exception:pass
except Exception:pass
print('BAKE_DEVICE',scene.cycles.device,devices,flush=True)

for meta in regions:
 name=meta['region']
 if args.region and name!=args.region:continue
 dest=D/name;charts=json.loads((dest/'charts.json').read_text());cfg=charts['config'];n=cfg['size'];margin=8 if cfg['padding']>=12 else 4
 fingerprint=hashlib.sha256((json.dumps(charts,sort_keys=True)+json.dumps(inv,sort_keys=True)+'.45/.25/64/64/v128_actual_dilation').encode()).hexdigest()
 if (dest/'bake.json').exists() and json.loads((dest/'bake.json').read_text()).get('input_sha256')==fingerprint:
  print(name,'REUSE_VERIFIED_BAKE',flush=True);continue
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 for image in list(bpy.data.images):
  if image.name.startswith('AO100_'):bpy.data.images.remove(image)
 image=bpy.data.images.new('AO100_'+name,width=n,height=n,alpha=False,float_buffer=True);image.colorspace_settings.name='Non-Color';image.generated_color=(1,1,1,1);image.pixels.foreach_set(np.ones(n*n*4,dtype=np.float32));image.update()
 mats={}
 for mode,radius in [('fixed',.45),('rigid',.25)]:
  m=bpy.data.materials.new(name+'_'+mode);m.use_nodes=True;nodes=m.node_tree.nodes;nodes.clear();ao=nodes.new('ShaderNodeAmbientOcclusion');ao.samples=64;ao.only_local=True;ao.inputs['Distance'].default_value=radius
  em=nodes.new('ShaderNodeEmission');out=nodes.new('ShaderNodeOutputMaterial');m.node_tree.links.new(ao.outputs['Color'],em.inputs['Color']);m.node_tree.links.new(em.outputs['Emission'],out.inputs['Surface']);tex=nodes.new('ShaderNodeTexImage');tex.image=image;nodes.active=tex;mats[mode]=m
 byid={r['renderer_id']:r for r in charts['rows']};groups={}
 for r in charts['rows']:groups.setdefault((r['vehicle'],r['receiver_mode'],r['receiver_group']),[]).append(r)
 receipt=[];started=time.time()
 for (vehicle,mode,group),receivers in groups.items():
  targetids={r['renderer_id'] for r in receivers};environment=[]
  for r in inv['renderers']:
   if r['vehicle']!=vehicle or cfg['lod'] not in r['lod_levels']:continue
   if mode=='fixed':ok=r['bake_mode']=='fixed'
   elif group.endswith('/LOD_shared_stable_subset'):ok=r['receiver_group']==group
   else:ok=r['bake_mode']=='rigid' and r['rigid_group']==group
   if ok:environment.append(r)
  if not targetids.issubset({r['renderer_id'] for r in environment}):raise ValueError('Receiver missing own environment '+group)
  verts=[];faces=[];normals=[];uvs=[];offset=0;target_faces=0;occ_faces=0
  for r in environment:
   z=np.load(inv['meshes'][str(r['mesh_id'])]['file']);tri=z['triangles'];mask=np.repeat(r.get('submesh_occluder',r['submesh_eligible']),z['counts']);mx=np.array(r['matrix']);v=(z['vertices']@mx[:3,:3].T+mx[:3,3])@C.T
   ns=z['normals']@np.linalg.inv(mx[:3,:3])@C.T;ns/=np.maximum(np.linalg.norm(ns,axis=1)[:,None],1e-20)
   cuv=np.full((len(tri),3,2),-2,dtype=np.float32)
   if r['renderer_id'] in targetids:
    cr=np.load(byid[r['renderer_id']]['chart_file']);cuv[cr['mask']]=cr['corner_uv'][cr['mask']];target_faces+=int(cr['mask'].sum())
   if np.linalg.det(C@mx[:3,:3])<0:tri=tri[:,[0,2,1]];cuv=cuv[:,[0,2,1]]
   verts.extend(v.tolist());faces.extend((tri[mask]+offset).tolist());normals.extend(ns[tri[mask]].reshape(-1,3).tolist());uvs.extend(cuv[mask].reshape(-1,2).tolist());offset+=len(v);occ_faces+=int(mask.sum())
  mesh=bpy.data.meshes.new(group);mesh.from_pydata(verts,[],faces);mesh.update()
  for polygon in mesh.polygons:polygon.use_smooth=True
  mesh.normals_split_custom_set(normals);mesh.uv_layers.new(name='PrivateGeometryAO').data.foreach_set('uv',np.asarray(uvs,dtype=np.float32).reshape(-1));mesh.materials.append(mats[mode]);obj=bpy.data.objects.new(group,mesh);scene.collection.objects.link(obj);obj.select_set(True);bpy.context.view_layer.objects.active=obj
  receipt.append(dict(vehicle=vehicle,mode=mode,group=group,receivers=[r['path'] for r in receivers],occluders=[r['path'] for r in environment],receiver_faces=target_faces,occluder_faces=occ_faces))
 scene.render.bake.margin=margin;scene.render.bake.margin_type='EXTEND';scene.cycles.samples=64
 print('BAKE',name,'groups',len(receipt),'size',n,flush=True);bpy.ops.object.bake(type='EMIT')
 scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB';scene.render.image_settings.color_depth='16';file=dest/'ao_linear.png';image.save_render(str(file),scene=scene)
 # Full float evidence is kept independently of the16bit transport PNG.
 pixels=np.empty(n*n*4,dtype=np.float32);image.pixels.foreach_get(pixels);np.save(dest/'ao_linear.npy',pixels.reshape(n,n,4)[:,:,0]);del pixels
 # Positive coverage control through the EXACT Blender target/dilation path:
 # initialized-white image, constant-black emission. It proves which pixels
 # actually receive a baked/dilated value even when real AO is naturally white.
 image.pixels.foreach_set(np.ones(n*n*4,dtype=np.float32));image.update()
 for material in mats.values():
  emission=next(node for node in material.node_tree.nodes if node.type=='EMISSION')
  for link in list(emission.inputs['Color'].links):material.node_tree.links.remove(link)
  emission.inputs['Color'].default_value=(0,0,0,1)
 scene.cycles.samples=1;bpy.ops.object.bake(type='EMIT');pixels=np.empty(n*n*4,np.float32);image.pixels.foreach_get(pixels);coverage=pixels.reshape(n,n,4)[:,:,0]<.01;np.save(dest/'actual_dilated_coverage.npy',coverage);del pixels
 result=dict(status='baked_requires_coverage_and_exported_GPU_review',input_sha256=fingerprint,image_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),size=n,margin=margin,cycles_samples=64,ao_samples=64,device=scene.cycles.device,devices=devices,radius_fixed_m=.45,radius_rigid_m=.25,only_local=True,receiver_and_occluder_masks_distinct=True,lod=cfg['lod'],no_superposed_lods=True,no_engine_tender_cross_shadow=True,actual_constant_black_coverage_control=True,actual_dilated_pixel_fraction=float(coverage.mean()),groups=receipt,elapsed_seconds=time.time()-started)
 (dest/'bake.json').write_text(json.dumps(result,indent=2));print(name,'BAKED',round(result['elapsed_seconds'],1),flush=True)
