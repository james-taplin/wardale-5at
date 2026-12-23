"""Bake cp106 fixed-engine contexts into retained/new charts, never mixed LODs."""
from pathlib import Path
import argparse,sys,json,hashlib,time
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--out',default=str(ROOT/'reference/cp106_artwork/ao'));ap.add_argument('--region')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
OUT=Path(args.out);load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
inv=load(OUT/'inventory.json');regions=load(OUT/'regions.json');C=np.array([[1,0,0],[0,0,1],[0,1,0]],float)
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.device='CPU';scene.render.bake.use_clear=False;scene.view_settings.view_transform='Raw'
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
for spec in regions['regions']:
    name=spec['region']
    if args.region and name!=args.region:continue
    dest=OUT/name;charts=load(dest/'charts.json');cfg=charts['config'];n=cfg['size'];margin=8 if cfg['padding']>=12 else 4
    fingerprint=hashlib.sha256((json.dumps(charts,sort_keys=True)+json.dumps(inv,sort_keys=True)+'cp106_fixed_refresh/.45/.25/16/32').encode()).hexdigest()
    if (dest/'bake.json').exists() and load(dest/'bake.json').get('input_sha256')==fingerprint:
        print(name,'REUSE_HASH_VERIFIED_BAKE',flush=True);continue
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    for image in list(bpy.data.images):
        if image.name.startswith('AO106_'):bpy.data.images.remove(image)
    image=bpy.data.images.new('AO106_'+name,width=n,height=n,alpha=False,float_buffer=True);image.colorspace_settings.name='Non-Color';image.pixels.foreach_set(np.ones(n*n*4,np.float32));image.update()
    mats={}
    for mode,radius in [('fixed',.45),('rigid',.25)]:
        m=bpy.data.materials.new(name+'_'+mode);m.use_nodes=True;nodes=m.node_tree.nodes;nodes.clear();ao=nodes.new('ShaderNodeAmbientOcclusion');ao.samples=32;ao.only_local=True;ao.inputs['Distance'].default_value=radius
        em=nodes.new('ShaderNodeEmission');out=nodes.new('ShaderNodeOutputMaterial');m.node_tree.links.new(ao.outputs['Color'],em.inputs['Color']);m.node_tree.links.new(em.outputs['Emission'],out.inputs['Surface']);tex=nodes.new('ShaderNodeTexImage');tex.image=image;nodes.active=tex;mats[mode]=m
    groups={}
    for r in charts['rows']:
        if r['vehicle']=='engine' and (r['receiver_mode']=='fixed' or r['new_faces']):groups.setdefault((r['receiver_mode'],r['receiver_group']),[]).append(r)
    receipt=[];started=time.time()
    for (mode,group),receivers in groups.items():
        targetids={r['renderer_id'] for r in receivers};byid={r['renderer_id']:r for r in receivers};environment=[]
        for r in inv['renderers']:
            if r['vehicle']!='engine' or cfg['lod'] not in r['lod_levels']:continue
            if mode=='fixed':ok=r['bake_mode']=='fixed'
            elif group.endswith('/LOD_shared_stable_subset'):ok=r['receiver_group']==group
            else:ok=r['bake_mode']=='rigid' and r['rigid_group']==group
            if ok:environment.append(r)
        assert targetids.issubset({r['renderer_id'] for r in environment}),('Receiver absent own environment',group)
        verts=[];faces=[];normals=[];uvs=[];offset=0;targetcount=0
        for r in environment:
            d=np.load(inv['meshes'][str(r['mesh_id'])]['file']);tri=d['triangles'];mask=np.repeat(r['submesh_eligible'],d['counts']);mx=np.array(r['matrix']);v=(d['vertices']@mx[:3,:3].T+mx[:3,3])@C.T
            ns=d['normals']@np.linalg.inv(mx[:3,:3])@C.T;ns/=np.maximum(np.linalg.norm(ns,axis=1)[:,None],1e-20)
            cuv=np.full((len(tri),3,2),-2,np.float32)
            if r['renderer_id'] in targetids:
                cr=np.load(byid[r['renderer_id']]['chart_file']);cuv[cr['mask']]=cr['corner_uv'][cr['mask']];targetcount+=int(cr['mask'].sum())
            if np.linalg.det(C@mx[:3,:3])<0:tri=tri[:,[0,2,1]];cuv=cuv[:,[0,2,1]]
            verts.extend(v.tolist());faces.extend((tri[mask]+offset).tolist());normals.extend(ns[tri[mask]].reshape(-1,3).tolist());uvs.extend(cuv[mask].reshape(-1,2).tolist());offset+=len(v)
        mesh=bpy.data.meshes.new(group);mesh.from_pydata(verts,[],faces);mesh.update()
        for polygon in mesh.polygons:polygon.use_smooth=True
        mesh.normals_split_custom_set(normals);mesh.uv_layers.new(name='PrivateGeometryAO').data.foreach_set('uv',np.asarray(uvs,np.float32).reshape(-1));mesh.materials.append(mats[mode]);obj=bpy.data.objects.new(group,mesh);scene.collection.objects.link(obj);obj.select_set(True);bpy.context.view_layer.objects.active=obj
        receipt.append(dict(mode=mode,group=group,receivers=[r['path'] for r in receivers],occluders=[r['path'] for r in environment],receiver_faces=targetcount,occluder_faces=len(faces)))
    scene.render.bake.margin=margin;scene.render.bake.margin_type='EXTEND';scene.cycles.samples=16
    print('BAKE',name,'groups',len(receipt),flush=True);bpy.ops.object.bake(type='EMIT')
    pixels=np.empty(n*n*4,np.float32);image.pixels.foreach_get(pixels);ao=pixels.reshape(n,n,4)[:,:,0].copy();np.save(dest/'ao_linear.npy',ao);del pixels
    assert np.isfinite(ao).all() and ao.min()>=0 and ao.max()<=1.00001
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB';scene.render.image_settings.color_depth='16';image.save_render(str(dest/'ao_linear.png'),scene=scene)
    image.pixels.foreach_set(np.ones(n*n*4,np.float32));image.update()
    for m in mats.values():
        em=next(node for node in m.node_tree.nodes if node.type=='EMISSION')
        for link in list(em.inputs['Color'].links):m.node_tree.links.remove(link)
        em.inputs['Color'].default_value=(0,0,0,1)
    scene.cycles.samples=1;bpy.ops.object.bake(type='EMIT');pixels=np.empty(n*n*4,np.float32);image.pixels.foreach_get(pixels);coverage=pixels.reshape(n,n,4)[:,:,0]<.01;np.save(dest/'coverage.npy',coverage)
    result=dict(status='baked_requires_coverage_export_and_visual_checks',region=name,input_sha256=fingerprint,ao_sha256=sha(dest/'ao_linear.npy'),coverage_sha256=sha(dest/'coverage.npy'),size=n,margin=margin,cycles_samples=16,ao_samples=32,devices=devices,only_local=True,lod=cfg['lod'],no_superposed_lods=True,fixed_excludes_moving=True,independent_receiver_occluder_membership=True,groups=receipt,seconds=time.time()-started)
    (dest/'bake.json').write_text(json.dumps(result,indent=2));print(name,'BAKED',round(result['seconds'],1),flush=True)
