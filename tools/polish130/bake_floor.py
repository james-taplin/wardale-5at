import bpy,numpy as np,json,time
from pathlib import Path
P=Path(r'B:\GitHub repo\ccl_5AT\reference\cp130_zfight');scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=64;scene.cycles.device='GPU';scene.cycles.seed=0;scene.render.bake.use_clear=False;scene.render.bake.margin=8;scene.render.bake.margin_type='EXTEND';scene.view_settings.view_transform='Raw'
pref=bpy.context.preferences.addons['cycles'].preferences;pref.compute_device_type='OPTIX';pref.get_devices();gpu=[x for x in pref.devices if x.type=='OPTIX'];assert gpu
for d in pref.devices:d.use=d in gpu
for lod in range(3):
 started=time.time();bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);z=np.load(P/f'floor-bake-{lod}.npz');mesh=bpy.data.meshes.new('corrected_fixed_engine');mesh.from_pydata(z['vertices'],[],z['faces']);mesh.update()
 for p in mesh.polygons:p.use_smooth=True
 mesh.normals_split_custom_set(z['normals']);mesh.uv_layers.new(name='ExistingAO').data.foreach_set('uv',z['uv'].reshape(-1));obj=bpy.data.objects.new('corrected_fixed_engine',mesh);scene.collection.objects.link(obj);obj.select_set(True);bpy.context.view_layer.objects.active=obj
 image=bpy.data.images.new('floor'+str(lod),width=4096,height=4096,alpha=False,float_buffer=True);image.colorspace_settings.name='Non-Color';image.pixels.foreach_set(np.ones(4096*4096*4,dtype='f4'));image.update()
 mat=bpy.data.materials.new('AO');mat.use_nodes=True;n=mat.node_tree.nodes;n.clear();ao=n.new('ShaderNodeAmbientOcclusion');ao.samples=64;ao.only_local=True;ao.inputs['Distance'].default_value=.45;em=n.new('ShaderNodeEmission');out=n.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(ao.outputs['Color'],em.inputs['Color']);mat.node_tree.links.new(em.outputs['Emission'],out.inputs['Surface']);tex=n.new('ShaderNodeTexImage');tex.image=image;n.active=tex;mesh.materials.append(mat)
 scene.cycles.samples=64;bpy.ops.object.bake(type='EMIT');a=np.empty(4096*4096*4,dtype='f4');image.pixels.foreach_get(a);np.save(P/f'floor-ao-{lod}.npy',a.reshape(4096,4096,4)[:,:,0]);image.pixels.foreach_set(np.ones_like(a));image.update()
 for link in list(em.inputs['Color'].links):mat.node_tree.links.remove(link)
 em.inputs['Color'].default_value=(0,0,0,1);scene.cycles.samples=1;bpy.ops.object.bake(type='EMIT');image.pixels.foreach_get(a);mask=a.reshape(4096,4096,4)[:,:,0]<.01;np.save(P/f'floor-coverage-{lod}.npy',mask)
 (P/f'floor-baked-{lod}.json').write_text(json.dumps(dict(lod=lod,device=[x.name for x in gpu],samples=64,ao_samples=64,radius=.45,pixels=int(mask.sum()),elapsed=time.time()-started)));print('FLOOR BAKED',lod,int(mask.sum()),time.time()-started,flush=True);bpy.data.images.remove(image)
