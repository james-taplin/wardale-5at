"""Stage fresh AO on current geometry; paint and all physics data are protected."""
from pathlib import Path
import argparse,copy,hashlib,json,re,shutil,sys,zlib,collections
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];P=R/'reference/cp129_polish/ao_clearance_v2';D=P/'full'
sys.path[:0]=[str(R/'tools/asset_reader'),str(Path(__file__).parent)]
import UnityPy,replace_ao_mesh
from UnityPy.enums import TextureFormat
from UnityPy.export.Texture2DConverter import image_to_texture2d
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def verified_ao(folder,bake,n):
    """Accept actual GPU coverage, or a separately calibrated local repair."""
    repair_file=folder/'local_repair.json';corrected=repair_file.exists()
    if corrected:
        repair=json.loads(repair_file.read_text(encoding='utf-8'))
        assert repair['status']=='passed_calibrated_visibility_and_base_probe_coverage'
        assert repair['source_bake_input_sha256']==bake['input_sha256']
        for file,digest in repair['original_files_sha256'].items():assert sha(file)==digest
        source=folder/'ao_linear_corrected.npy';coverage=folder/'corrected_coverage.npy'
        assert sha(source)==repair['corrected_image_sha256'] and sha(coverage)==repair['corrected_coverage_sha256']
        review_file=folder/'ao-coverage-review-corrected.json'
    else:
        source=folder/'ao_linear.npy';coverage=folder/'actual_dilated_coverage.npy';review_file=folder/'ao-coverage-review.json'
    review=json.loads(review_file.read_text(encoding='utf-8'))
    assert review['status']=='passed_linear_AO_and_actual_base_coverage_requires_visual_mip_review'
    assert review['receiver_pixel_centres_unbaked']==0 and review['base_flagged_area_m2']==0
    assert review['input_sha256']==bake['input_sha256'] and review['charts_sha256']==sha(folder/'charts.json')
    if corrected:assert review['corrected_repair_receipt_sha256']==sha(repair_file)
    raw=np.load(source);assert raw.shape==(n,n)and np.isfinite(raw).all()and raw.min()>=0 and raw.max()<=1.00001
    return raw,np.load(coverage),dict(region=folder.name,source=str(source),source_sha256=sha(source),coverage_sha256=sha(coverage),review=str(review_file),review_sha256=sha(review_file),calibrated_local_repair=corrected)
def crc(e):
    n=0
    for f in next(iter(e.files.values())).files.values():n=zlib.crc32(f.reader.bytes if hasattr(f,'reader')else f.bytes,n)
    return n
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);ap.add_argument('--pilot',action='store_true');ap.add_argument('--regions',nargs='+');ap.add_argument('--strength',type=float,default=.7);args=ap.parse_args()
    inv=json.loads((P/'geometry-inventory.json').read_text(encoding='utf-8'));regions=json.loads((D/'regions.json').read_text(encoding='utf-8'))['regions'];base=R/'build_out/polish129_geometry_clearance_v2/Wardale 5AT'
    assert sha(base/'ccl_bundle')=='118d0ef847e3b568d6529e9d1aaf6b34cc47ffd5f779c6da15419be88bfac2db'
    if args.regions:
        assert args.pilot,'Region subsets are diagnostic only'
        regions=[s for s in regions if s['region']in args.regions];assert len(regions)==len(args.regions)
    out=R/'build_out'/args.out;assert not out.exists();e=UnityPy.load(str(base/'ccl_bundle'));original=UnityPy.load(str(base/'ccl_bundle'));o={x.path_id:x for x in e.objects};orig={x.path_id:x for x in original.objects};before={i:x.get_raw_data()for i,x in orig.items()};added=[];changed=set();proofs=[]
    def new(label,template,tree):
        pid=int.from_bytes(hashlib.sha256(('5AT/AO129/'+label).encode()).digest()[:8],'little',signed=True);assert pid not in o
        obj=copy.copy(o[template]);obj.path_id=pid;obj.data=None;obj.save_typetree(tree);obj.assets_file.objects[pid]=obj;o[pid]=obj;added.append(pid);return pid
    def t(i):return orig[i].read_typetree()
    materials={i:t(i)for i,x in orig.items()if x.type.name=='Material'};shaders={i:t(i).get('m_ParsedForm',{}).get('m_Name')for i,x in orig.items()if x.type.name=='Shader'}
    categories={int(k):v for k,v in inv['material_categories'].items()};texture_template=next(i for i,x in orig.items()if x.type.name=='Texture2D'and t(i).get('m_ColorSpace')==0)
    old_ao={}
    for mid,material in materials.items():
        descriptor=dict(material['m_SavedProperties']['m_TexEnvs']).get('_GeometryAOMap')
        if descriptor and descriptor['m_Texture']['m_PathID']:
            old_ao.setdefault(categories.get(mid,'hardware'),set()).add(descriptor['m_Texture']['m_PathID'])
    assert all(len(ids)==1 for ids in old_ao.values()) and len(set(next(iter(ids))for ids in old_ao.values()))==4
    source_meshes={}
    for mid,meta in inv['meshes'].items():
        if not meta.get('primitive'):assert hashlib.sha256(before[int(mid)]).hexdigest()==meta['raw_sha256']
    finished=[]
    for region in regions:
        file=D/region['region']/'bake.json'
        if file.exists():finished.append(region)
        elif not args.pilot:raise ValueError('Required bake missing '+region['region'])
    assert finished
    if not args.pilot:
        assert {s['region']for s in finished}=={c+str(l)for c in ['engine','hardware','cab','tender']for l in range(3)}
    textures={};textureproof=[];rows={};points=[];coverage_proofs=[]
    for cat in ['engine','cab','tender','hardware']:
        specs=[s for s in finished if s['config']['category']==cat]
        if not specs:
            if args.pilot:continue
            raise ValueError('AO domain not baked '+cat)
        n=specs[0]['config']['atlas_size'];a=np.ones((n,n,4),dtype='u1')*255
        for spec in specs:
            folder=D/spec['region'];charts=json.loads((folder/'charts.json').read_text(encoding='utf-8'));cfg=charts['config'];bake=json.loads((folder/'bake.json').read_text(encoding='utf-8'))
            expected=hashlib.sha256((json.dumps(charts,sort_keys=True)+json.dumps(inv,sort_keys=True)+'.45/.25/64/64/v128_actual_dilation').encode()).hexdigest();assert bake['input_sha256']==expected
            raw,valid,coverage_proof=verified_ao(folder,bake,n);coverage_proofs.append(coverage_proof)
            a[:,:,cfg['component']]=np.rint(np.clip(np.flipud(raw),0,1)*255).astype('u1')
            # Three independent scalar GPU controls per exported LOD channel.
            candidates=np.flatnonzero(valid);step=max(1,len(candidates)//250000);candidates=candidates[::step];values=raw.reshape(-1)[candidates]
            for target in [.15,.5,.95]:
                index=int(candidates[np.argmin(np.abs(values-target))]);y,x=divmod(index,n);yy=n-1-y
                points.append(dict(texture_name='5AT128_geometry_AO_'+cat+'_linear_G_R_B_LODs',layer=cfg['vertex_layer'],u=(x+.5)/n,v=(y+.5)/n,expected=float(a[yy,x,cfg['component']])/255,target=target))
            for row in charts['rows']:rows.setdefault(row['renderer_id'],[]).append((row,cfg))
        image=Image.fromarray(a,'RGBA');file=D/(cat+'_AO_RGB_LODs_linear.png');image.save(file);payload=[];mip=image
        while True:
            data,fmt=image_to_texture2d(mip,TextureFormat.BC7);assert fmt==TextureFormat.BC7;payload.append(data)
            if mip.width==1:break
            pixels=np.asarray(mip,dtype='f4').reshape(mip.height//2,2,mip.width//2,2,4).mean((1,3));mip=Image.fromarray(np.rint(pixels).astype('u1'),'RGBA')
        tree=copy.deepcopy(t(texture_template));tree.update(m_Name='5AT128_geometry_AO_'+cat+'_linear_G_R_B_LODs',m_Width=n,m_Height=n,m_MipCount=len(payload),m_CompleteImageSize=sum(map(len,payload)),m_TextureFormat=int(TextureFormat.BC7),m_ColorSpace=0,m_StreamData=dict(offset=0,size=0,path=''));tree['image data']=b''.join(payload);tree['m_TextureSettings'].update(m_FilterMode=2,m_Aniso=4,m_WrapU=1,m_WrapV=1,m_WrapW=1)
        # Replace the four supported private maps in place. Retaining obsolete
        # preloaded AO objects would waste~53MiB of resident GPU texture data.
        tid=next(iter(old_ao[cat]));textures[cat]=tid;o[tid].save_typetree(tree);changed.add(tid)
        textureproof.append(dict(category=cat,id=tid,size=n,mips=len(payload),bytes=sum(map(len,payload)),previous_bytes=t(tid)['m_CompleteImageSize'],linear=True,reuses_existing_private_texture_id=True,channels='LOD0 green, LOD1 red, LOD2 blue; shared fixed receivers use LOD0 reference'))
        print('TEXTURE',cat,n,sum(map(len,payload)),flush=True)
        del a,raw,image,mip,valid,candidates,values
    if not args.pilot:
        for row in inv['renderers']:
            src=np.load(inv['meshes'][str(row['mesh_id'])]['file']);tri=src['triangles'];mx=np.asarray(row['matrix']);world=src['vertices']@mx[:3,:3].T+mx[:3,3]
            area=np.linalg.norm(np.cross(world[tri[:,1]]-world[tri[:,0]],world[tri[:,2]]-world[tri[:,0]]),axis=1)*.5
            required=np.repeat(row['submesh_eligible'],src['counts'])&(area>1e-12)
            if required.any():assert row['renderer_id']in rows,('Uncharted real receiver',row['path'])
    mesh_template=next(i for i,x in orig.items()if x.type.name=='Mesh');proposal_dir=D/'proposals';proposal_dir.mkdir(exist_ok=True);normal_proof={}
    def source_mesh(row):
        meta=inv['meshes'].get(str(row['mesh_id']))
        if row['mesh_id']in orig:return orig[row['mesh_id']]
        assert meta and meta.get('primitive');p=meta['primitive'];bundle=UnityPy.load(p['support_bundle']);return next(x for x in bundle.objects if x.path_id==p['support_mesh_id'])
    def apply_row(row,corner=None,layers=None,method='charted'):
        source=source_mesh(row);h,parts,tri=replace_ao_mesh.decode(source);count=source.read_typetree()['m_VertexData']['m_VertexCount']
        if corner is None:corner=np.zeros((len(tri),3,2),dtype='f4');layers=np.zeros(len(tri),dtype='f4')
        sources=list(range(count));uv=[[0.,0.]for _ in sources];ls=[0. for _ in sources];used=set();seen={};nt=[]
        for face,coords,layer in zip(tri,corner,layers):
            outface=[]
            for old,val in zip(face,coords):
                old=int(old);key=(old,float(val[0]),float(val[1]),float(layer))
                if key not in seen:
                    index=old if old not in used else len(sources)
                    if index==len(sources):sources.append(old);uv.append(val.tolist());ls.append(float(layer))
                    else:uv[index]=val.tolist();ls[index]=float(layer)
                    seen[key]=index;used.add(old)
                outface.append(seen[key])
            nt.append(outface)
        proposal=proposal_dir/(str(row['renderer_id'])+'.npz');np.savez_compressed(proposal,source_vertex_indices=sources,newtriangles=nt,ao_uv=np.asarray(uv,dtype='f4'),ao_layer=np.asarray(ls,dtype='f4'));basis=np.load(proposal)
        target=new('visual_mesh_'+str(row['renderer_id']),mesh_template,source.read_typetree());proof=replace_ao_mesh.apply(o[target],source.read_typetree(),basis,basis['ao_uv'],source);proof.update(renderer_id=row['renderer_id'],renderer=row['path'],source_mesh_id=row['mesh_id'],target_mesh_id=target,proposal=str(proposal),method=method)
        mf=copy.deepcopy(t(row['mesh_filter_id']));mf['m_Mesh']=dict(m_FileID=0,m_PathID=target);o[row['mesh_filter_id']].save_typetree(mf);changed.add(row['mesh_filter_id']);proofs.append(proof);source_meshes[row['renderer_id']]=source;normal_proof[row['renderer_id']]=proof;return target
    for rid,entries in rows.items():
        row=entries[0][0];source=np.load(inv['meshes'][str(row['mesh_id'])]['file']);tri=source['triangles'];corner=np.zeros((len(tri),3,2),dtype='f4');layers=np.zeros(len(tri),dtype='f4');owned=np.zeros(len(tri),bool)
        for rr,cfg in entries:
            chart=np.load(rr['chart_file']);assert not(owned&chart['material_mask']).any();owned|=chart['material_mask'];corner[chart['mask']]=chart['corner_uv'][chart['mask']];layers[chart['mask']]=cfg['vertex_layer']
        apply_row(row,corner,layers)
    # Native fallback cab needs the same corner solution, not stale previous AO.
    def normalized(path):return re.sub(r'/native_state_slot_\d+_[^/]+','',path)
    normal={normalized(row['path']):row for row in inv['renderers']if row['path'].startswith('PROTO5AT_interior/')}
    proxy=[]
    for row in inv['exclusions']:
        if row['reason']!='fallback_cab_duplicate':continue
        path='PROTO5AT_interior/'+row['path'].split('/[interior LOD]/',1)[1];match=normal.get(normalized(path))
        if not match or match['renderer_id']not in normal_proof:continue
        p=normal_proof[match['renderer_id']];source=source_mesh(row);h,parts,tri=replace_ao_mesh.decode(source);nh,nparts,ntri=replace_ao_mesh.decode(source_mesh(match))
        attrs=['m_Vertices','m_Normals','m_Tangents','m_Colors']+['m_UV'+str(k)for k in range(8)if k!=2]
        equal=tri.shape==ntri.shape and [len(p)for p in parts]==[len(p)for p in nparts]
        if equal:
            for attr in attrs:
                a=getattr(h,attr,None);b=getattr(nh,attr,None)
                if a and b:equal&=np.array_equal(np.asarray(a)[tri],np.asarray(b)[ntri])
                elif bool(a)!=bool(b):equal=False
        if not equal:continue
        basis=np.load(p['proposal']);corner=basis['ao_uv'][basis['newtriangles']];layers=basis['ao_layer'][basis['newtriangles']][:,0];target=apply_row(row,corner,layers,'exact_equivalent_fallback_corner_transfer');proxy.append(dict(renderer=row['path'],target=target))
    shader_map={name:i for i,name in shaders.items()};bound=[]
    for mid,tree0 in materials.items():
        name=shaders.get(tree0['m_Shader']['m_PathID']);props=tree0['m_SavedProperties'];floats=dict(props['m_Floats']);cat=categories.get(mid,'hardware')
        if 'Geometry AO'not in (name or '')and not(name=='Standard'and floats.get('_Mode',0)==0 and any(mid in row['materials']and row.get('receiver')for row in inv['renderers'])):continue
        tree=copy.deepcopy(tree0)
        if name=='Standard':tree['m_Shader']=dict(m_FileID=0,m_PathID=shader_map['5AT/Standard Geometry AO'])
        maps=dict(tree['m_SavedProperties']['m_TexEnvs']);f=dict(tree['m_SavedProperties']['m_Floats'])
        if cat in textures:maps['_GeometryAOMap']=dict(m_Texture=dict(m_FileID=0,m_PathID=textures[cat]),m_Scale=dict(x=1.,y=1.),m_Offset=dict(x=0.,y=0.));f['_GeometryAOStrength']=args.strength
        else:f['_GeometryAOStrength']=0.
        tree['m_SavedProperties']['m_TexEnvs']=list(maps.items());tree['m_SavedProperties']['m_Floats']=list(f.items());o[mid].save_typetree(tree);changed.add(mid);bound.append(mid)
    # Recover CP127 group boundaries without altering any surviving reference.
    sys.path.insert(0,str(R/'tools/polish129'))
    from repair_explosion_groups import repair as repair_explosion, serialization_snapshot
    serialization_repairs=[repair_explosion(o)]
    negative_serialization=serialization_snapshot(orig)
    changed.update(p['object_id']for p in serialization_repairs)
    # Any remaining uncharted consumer of a reused AO material must be neutral.
    mf_by_go={t(i)['m_GameObject']['m_PathID']:i for i,x in orig.items()if x.type.name=='MeshFilter'};neutral=[]
    for rid,obj in orig.items():
        if obj.type.name!='MeshRenderer'or rid in normal_proof:continue
        tree=t(rid);go=tree['m_GameObject']['m_PathID'];fid=mf_by_go.get(go)
        if fid is None or not any(p['m_PathID']in bound for p in tree['m_Materials']):continue
        mesh=t(fid)['m_Mesh'];mid=mesh['m_PathID']
        if mesh['m_FileID']!=0 or mid not in orig:continue
        if not t(mid)['m_VertexData']['m_Channels'][6]['dimension']:continue
        row=dict(renderer_id=rid,path='neutral/'+t(go)['m_Name'],mesh_id=mid,mesh_filter_id=fid);apply_row(row,method='nonreceiver_private_selector_zero');neutral.append(rid)
    ab=next(i for i,x in orig.items()if x.type.name=='AssetBundle');tree=copy.deepcopy(t(ab));assert len(tree['m_Container'])==1;tree['m_PreloadTable'].extend(dict(m_FileID=0,m_PathID=i)for i in added);tree['m_Container'][0][1]['preloadSize']=len(tree['m_PreloadTable']);o[ab].save_typetree(tree);changed.add(ab)
    package=out/'Wardale 5AT';shutil.copytree(base,package);file=package/'ccl_bundle';file.write_bytes(next(iter(e.files.values())).save(packer=(67,65)));del e;v=UnityPy.load(str(file));vo={x.path_id:x for x in v.objects};assert set(vo)-set(orig)==set(added)
    for i,raw in before.items():
        if i not in changed:assert vo[i].get_raw_data()==raw,('Unrelated object changed',i)
    for proof in proofs:
        b=np.load(proof['proposal']);replace_ao_mesh.verify(source_meshes[proof['renderer_id']],vo[proof['target_mesh_id']],b,b['ao_uv'],proof)
    report=dict(status='pilot_export_requires_native_and_visual_validation'if args.pilot else'fresh_AO_export_requires_native_and_visual_validation',candidate=str(file),candidate_sha256=sha(file),candidate_crc=crc(v),baseline=str(base/'ccl_bundle'),baseline_sha256=sha(base/'ccl_bundle'),strength=args.strength,added_ids=added,changed_ids=sorted(changed),all_other_source_objects_exact=True,all_original_mesh_objects_and_collider_data_exact=True,all_original_texture_objects_and_paint_streams_exact=True,textures=textureproof,materials=bound,meshes=proofs,fallbacks=proxy,neutralized_nonreceivers=neutral,regions=[s['region']for s in finished],native_shaders_reused_no_new_shader=True,texture_bytes=sum(t['bytes']for t in textureproof))
    report['all_original_texture_objects_and_paint_streams_exact']=False
    report['all_original_non_AO_texture_objects_and_paint_streams_exact']=True
    report['replaced_private_AO_texture_ids']=sorted(textures.values())
    report['private_AO_gpu_bytes_delta']=sum(t['bytes']-t['previous_bytes']for t in textureproof)
    report['coverage_proofs']=coverage_proofs
    report['serialization_repairs']=serialization_repairs
    for p in serialization_repairs:
        exported=vo[p['object_id']].read_typetree()
        assert exported['affectedGosLengths']==p['new_lengths']
        assert hashlib.sha256(json.dumps(exported['affectedGos'],sort_keys=True).encode()).hexdigest()==p['runtime_targets_sha256']
    (out/'serialization-snapshot.json').write_text(json.dumps(dict(candidate_sha256=report['candidate_sha256'],negative=negative_serialization,candidate=serialization_snapshot(vo)),indent=2),encoding='utf-8')
    (out/'gpu-sample-points.json').write_text(json.dumps(dict(points=points),indent=2),encoding='utf-8')
    (out/'candidate-receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in report.items()if k not in ['meshes','added_ids','changed_ids','materials','fallbacks','neutralized_nonreceivers','coverage_proofs']}),flush=True)
if __name__=='__main__':main()
