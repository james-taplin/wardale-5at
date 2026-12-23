"""Export visual-only native CCL derivative. No install, no release ZIP."""
import sys,copy,json,hashlib,shutil,zlib,collections,re
from pathlib import Path
import numpy as np
from PIL import Image
R=Path(r'B:\GitHub repo\ccl_5AT');P=R/'reference/cp100_geometry_ao';D=P/'full';sys.path[:0]=[str(R/'tools/asset_reader'),str(Path(__file__).parent)]
import UnityPy,native_ao_mesh
from UnityPy.enums import TextureFormat
from UnityPy.export.Texture2DConverter import image_to_texture2d
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def clone(template,pid,tree):
 o=copy.copy(template);o.path_id=pid;o.data=None;o.save_typetree(tree);o.assets_file.objects[pid]=o;return o
def crc(e):
 v=0
 for f in next(iter(e.files.values())).files.values():v=zlib.crc32(f.reader.bytes if hasattr(f,'reader') else f.bytes,v)
 return v
inv=json.loads((P/'geometry-inventory.json').read_text());regions=json.loads((D/'regions.json').read_text());assert sha(inv['baseline'])==inv['sha256']=='1b3d2a3bd57e764dcfadebe44a75c615488769531fe61ee29c521294665e8a08'
e=UnityPy.load(inv['baseline']);o={x.path_id:x for x in e.objects};base=UnityPy.load(inv['baseline']);orig={x.path_id:x for x in base.objects};before={i:sha0.get_raw_data() for i,sha0 in orig.items()};added=[];changed=set();proofs=[]
material_categories=dict(regions['material_categories']);native_paint_contract=[]
for x in orig.values():
 if x.type.name!='MonoBehaviour':continue
 t=x.read_typetree()
 if 'Paint' not in t or 'Substitutions' not in t:continue
 for pair in t['Substitutions']:
  a,b=pair['Original'],pair['Substitute'];assert a['m_FileID']==b['m_FileID']==0;source_category=material_categories[str(a['m_PathID'])];material_categories[str(b['m_PathID'])]=source_category;native_paint_contract.append(dict(paint=t['Paint'],original=a['m_PathID'],substitute=b['m_PathID'],AO_category=source_category))
def new(label):
 i=int.from_bytes(hashlib.sha256(('5AT/AO100/full/'+label).encode()).digest()[:8],'little',signed=True);assert i and i not in o;added.append(i);return i
support=UnityPy.load(str(P/'support/ao100_support'));shaders={};st=next(x for x in e.objects if x.type.name=='Shader')
for s in support.objects:
 if s.type.name!='Shader':continue
 t=s.read_typetree();name=t['m_ParsedForm']['m_Name']
 if not name.startswith('5AT/'):continue
 assert not t['m_NonModifiableTextures']
 for dep in t['m_Dependencies']:
  path=s.assets_file.externals[dep['m_FileID']-1].path;assert dep['m_FileID'] and path=='Resources/unity_builtin_extra';dep['m_FileID']=next(j+1 for j,v in enumerate(st.assets_file.externals) if v.path==path)
 i=new(name);o[i]=clone(st,i,t);shaders[name]=i
assert len(shaders)==3
texture_template=next(x for x in e.objects if x.type.name=='Texture2D' and x.read_typetree().get('m_ColorSpace')==0);textures={};textureproof=[];rows={};gpu_points=[]
for category in ['engine','cab','tender','hardware']:
 specs=[m for m in regions['regions'] if m['config']['category']==category];n=specs[0]['config']['atlas_size'];a=np.ones((n,n,4),np.float32)
 for spec in specs:
  dest=D/spec['region'];cfg=spec['config'];bake=json.loads((dest/'bake.json').read_text());charts=json.loads((dest/'charts.json').read_text());fingerprint=hashlib.sha256((json.dumps(charts,sort_keys=True)+json.dumps(inv,sort_keys=True)+'.45/.25/16/32/v2_actual_dilation').encode()).hexdigest();assert bake['input_sha256']==fingerprint,('Stale bake rejected',spec['region']);assert bake['status'].startswith('baked') and sha(dest/'ao_linear.png')==bake['image_sha256'];raw=np.load(dest/'ao_linear.npy');assert raw.shape==(n,n) and np.isfinite(raw).all() and raw.min()>=0 and raw.max()<=1.00001
  a[:,:,cfg['component']]=np.flipud(raw)
  physical=np.load(dest/'surface_pixel_mask.npy');smooth=(np.abs(raw-np.roll(raw,1,0))<.025)&(np.abs(raw-np.roll(raw,1,1))<.025)&physical
  for target_value in [0.,.5,1.]:
   difference=np.where(smooth,np.abs(raw-target_value),np.inf);y,x=np.unravel_index(np.argmin(difference),raw.shape);gpu_points.append(dict(texture_name='5AT_geometry_AO_'+category+'_linear_G_R_B_LODs',layer=cfg['vertex_layer'],u=float((x+.5)/n),v=float((y+.5)/n),expected=float(raw[y,x]),target=target_value))
  charts=json.loads((dest/'charts.json').read_text())
  for row in charts['rows']:rows.setdefault(row['renderer_id'],[]).append((row,cfg))
 image=Image.fromarray(np.rint(a*255).astype('uint8'),'RGBA');image.save(D/(category+'_AO_RGB_LODs_linear.png'));im=image;payload=[]
 while True:
  data,fmt=image_to_texture2d(im,TextureFormat.BC7);assert fmt==TextureFormat.BC7;payload.append(data)
  if im.width==1:break
  b=np.asarray(im,dtype=np.float32).reshape(im.height//2,2,im.width//2,2,4).mean((1,3));im=Image.fromarray(np.rint(b).astype('uint8'),'RGBA')
 tid=new(category+'_linear_texture');t=copy.deepcopy(texture_template.read_typetree());t.update(m_Name='5AT_geometry_AO_'+category+'_linear_G_R_B_LODs',m_Width=n,m_Height=n,m_MipCount=len(payload),m_CompleteImageSize=sum(map(len,payload)),m_TextureFormat=int(TextureFormat.BC7),m_ColorSpace=0,m_StreamData=dict(offset=0,size=0,path=''));t['image data']=b''.join(payload);t['m_TextureSettings'].update(m_FilterMode=2,m_Aniso=2,m_WrapU=1,m_WrapV=1,m_WrapW=1);o[tid]=clone(texture_template,tid,t);textures[category]=tid;textureproof.append(dict(category=category,id=tid,size=n,mips=len(payload),bytes=sum(map(len,payload)),channels='LOD0 green LOD1 red LOD2 blue; alpha white',linear=True))
 print('TEXTURE',category,n,sum(map(len,payload)),flush=True)
colliders={};mfcount=collections.Counter()
for i,x in orig.items():
 if x.type.name=='MeshCollider':
  t=x.read_typetree();colliders[i]=t['m_Mesh']
 if x.type.name=='MeshFilter':
  t=x.read_typetree();mfcount[(t['m_Mesh']['m_FileID'],t['m_Mesh']['m_PathID'])]+=1
collision_meshes={p['m_PathID'] for p in colliders.values() if p['m_FileID']==0};mesh_template=next(x for x in e.objects if x.type.name=='Mesh');source_objects={};proposal_dir=D/'proposals';proposal_dir.mkdir(exist_ok=True)
for rid,parts in rows.items():
 row=parts[0][0];mid=row['mesh_id'];mi=inv['meshes'][str(mid)];src=np.load(mi['file']);tri=src['triangles'];corner=np.zeros((len(tri),3,2),np.float32);layers=np.zeros(len(tri),np.float32);owned=np.zeros(len(tri),bool)
 for rr,cfg in parts:
  z=np.load(rr['chart_file']);assert not (owned&z['material_mask']).any();owned|=z['material_mask'];corner[z['mask']]=z['corner_uv'][z['mask']];layers[z['mask']]=cfg['vertex_layer']
 sources=list(range(len(src['vertices'])));uv=np.zeros((len(sources),2),np.float32).tolist();ls=np.zeros(len(sources),np.float32).tolist();used=set();seen={};newtri=[]
 for face,cu,layer in zip(tri,corner,layers):
  out=[]
  for old,val in zip(face,cu):
   old=int(old);key=(old,*val.tolist(),float(layer))
   if key not in seen:
    ix=old if old not in used else len(sources)
    if ix==len(sources):sources.append(old);uv.append(val.tolist());ls.append(float(layer))
    else:uv[ix]=val.tolist();ls[ix]=float(layer)
    seen[key]=ix;used.add(old)
   out.append(seen[key])
  newtri.append(out)
 pp=proposal_dir/(str(rid)+'.npz');np.savez_compressed(pp,source_vertex_indices=sources,newtriangles=newtri,ao_uv=np.array(uv,np.float32),ao_layer=np.array(ls,np.float32));basis=np.load(pp)
 primitive=mi.get('primitive');mf=orig[row['mesh_filter_id']].read_typetree();ptr=mf['m_Mesh'];shared=primitive or mid in collision_meshes or mfcount[(ptr['m_FileID'],mid)]>1
 if primitive:
  pe=UnityPy.load(primitive['support_bundle']);source=next(x for x in pe.objects if x.path_id==primitive['support_mesh_id']);source_objects[rid]=source
 else:source=orig[mid];source_objects[rid]=source
 if shared:
  targetid=new('visual_mesh_'+str(rid));target=clone(mesh_template,targetid,source.read_typetree());o[targetid]=target;mf['m_Mesh']=dict(m_FileID=0,m_PathID=targetid);o[row['mesh_filter_id']].save_typetree(mf);changed.add(row['mesh_filter_id'])
 else:target=o[mid];targetid=mid;changed.add(mid)
 proof=native_ao_mesh.apply(target,source.read_typetree(),basis,basis['ao_uv'],source);proof.update(renderer_id=rid,renderer=row['path'],proposal=str(pp),source_mesh_id=mid,target_mesh_id=targetid,visual_clone=bool(shared),collider_source_preserved=mid in collision_meshes,primitive=primitive);proofs.append(proof)
def normalized_path(path):return re.sub(r'/native_state_slot_\d+_[^/]+','',path)
normal_by_path={normalized_path(row['path']):row for row in inv['renderers'] if row['path'].startswith('PROTO5AT_interior/')};normal_proof={p['renderer_id']:p for p in proofs};proxy=[]
for row in inv['exclusions']:
 if row['reason']!='fallback_cab_duplicate':continue
 path='PROTO5AT_interior/'+row['path'].split('/[interior LOD]/',1)[1];normal=normal_by_path.get(normalized_path(path))
 if normal is None or row['materials']!=normal['materials']:continue
 assert np.array_equal(row['matrix'],normal['matrix']),('Proxy world transform mismatch',row['path'])
 npf=normal_proof[normal['renderer_id']];normal_source=source_objects[normal['renderer_id']];source=orig.get(row['mesh_id'],normal_source);h,parts,tri=native_ao_mesh.decode(source);nh,nparts,ntri=native_ao_mesh.decode(normal_source)
 assert [len(p) for p in parts]==[len(p) for p in nparts]
 for attr in ['m_Vertices','m_Normals','m_Tangents','m_Colors','m_UV0','m_UV1']:
  a=getattr(h,attr,None);b=getattr(nh,attr,None)
  if a is None or not len(a):assert b is None or not len(b)
  else:assert b is not None and np.array_equal(np.array(a)[tri],np.array(b)[ntri]),('Proxy source corner attribute mismatch',row['path'],attr)
 assert normal['receiver_mode']=='rigid','Only identical self/rigid cab proxy groups can reuse the AO'
 if row['mesh_id']==normal['mesh_id']:
  targetid=npf['target_mesh_id'];method='same source mesh material world transform and rigid context; shared visual derivative'
 else:
  basis=np.load(npf['proposal']);cuv=basis['ao_uv'][basis['newtriangles']];clayer=basis['ao_layer'][basis['newtriangles']][:,0];count=source.read_typetree()['m_VertexData']['m_VertexCount'];sources=list(range(count));uv=[[0.,0.] for _ in sources];ls=[0. for _ in sources];used=set();seen={};newtri=[]
  for face,coords,layer in zip(tri,cuv,clayer):
   nt=[]
   for old,val in zip(face,coords):
    old=int(old);key=(old,*val.tolist(),float(layer))
    if key not in seen:
     ix=old if old not in used else len(sources)
     if ix==len(sources):sources.append(old);uv.append(val.tolist());ls.append(float(layer))
     else:uv[ix]=val.tolist();ls[ix]=float(layer)
     used.add(old);seen[key]=ix
    nt.append(seen[key])
   newtri.append(nt)
  pp=proposal_dir/('proxy_'+str(row['renderer_id'])+'.npz');np.savez_compressed(pp,source_vertex_indices=sources,newtriangles=newtri,ao_uv=np.array(uv,np.float32),ao_layer=np.array(ls,np.float32));basis=np.load(pp);targetid=new('proxy_visual_mesh_'+str(row['renderer_id']));o[targetid]=clone(mesh_template,targetid,source.read_typetree());proof=native_ao_mesh.apply(o[targetid],source.read_typetree(),basis,basis['ao_uv'],source);proof.update(renderer_id=row['renderer_id'],renderer=row['path'],proposal=str(pp),source_mesh_id=row['mesh_id'],target_mesh_id=targetid,visual_clone=True,proxy_source_receiver_id=normal['renderer_id']);proofs.append(proof);source_objects[row['renderer_id']]=source;method='exact triangle-corner attributes but remapped source slots; own source cloned and original records retained'
 mf=orig[row['mesh_filter_id']].read_typetree();mf['m_Mesh']=dict(m_FileID=0,m_PathID=targetid);o[row['mesh_filter_id']].save_typetree(mf);changed.add(row['mesh_filter_id']);proxy.append(dict(renderer=row['path'],source_receiver=normal['path'],method=method,target_mesh_id=targetid,triangle_corner_attributes_exact=True,material_ids_and_world_matrix_exact=True,receiver_mode=normal['receiver_mode'],receiver_group=normal['receiver_group']))
materials=[];mapping={'Standard':'5AT/Standard Geometry AO','5AT/Dry Interior':'5AT/Dry Interior Geometry AO','5AT/Matte Underframe':'5AT/Matte Underframe Geometry AO'}
for i,x in list(orig.items()):
 if x.type.name!='Material':continue
 t=x.read_typetree();s=orig.get(t['m_Shader']['m_PathID']);name=s.read_typetree().get('m_ParsedForm',{}).get('m_Name') if s else None
 if name not in mapping or dict(t['m_SavedProperties']['m_Floats']).get('_Mode',0)!=0:continue
 cat=material_categories[str(i)];t['m_Shader']=dict(m_FileID=0,m_PathID=shaders[mapping[name]]);t['m_SavedProperties']['m_TexEnvs'].append(('_GeometryAOMap',dict(m_Texture=dict(m_FileID=0,m_PathID=textures[cat]),m_Scale=dict(x=1.,y=1.),m_Offset=dict(x=0.,y=0.))));strength=.35;t['m_SavedProperties']['m_Floats'].append(('_GeometryAOStrength',strength));o[i].save_typetree(t);changed.add(i);materials.append(dict(id=i,name=t['m_Name'],before_shader=name,after_shader=mapping[name],category=cat,strength=strength))
ab=next(x for x in e.objects if x.type.name=='AssetBundle');t=ab.read_typetree();assert len(t['m_Container'])==1;t['m_PreloadTable'].extend(dict(m_FileID=0,m_PathID=i) for i in added);t['m_Container'][0][1]['preloadSize']=len(t['m_PreloadTable']);ab.save_typetree(t);changed.add(ab.path_id)
dest=R/'build_out/ao100_candidate';package=dest/'Wardale 5AT';package.mkdir(parents=True,exist_ok=True);source=R/'build_out/release100_beta/Wardale 5AT'
for f in source.rglob('*'):
 if f.is_file() and f.name!='ccl_bundle':
  target=package/f.relative_to(source);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,target)
file=package/'ccl_bundle';file.write_bytes(next(iter(e.files.values())).save(packer=(67,65)));delivered=UnityPy.load(str(file));objects={x.path_id:x for x in delivered.objects};assert set(objects)-set(orig)==set(added)
for i in orig:
 if i not in changed:assert objects[i].get_raw_data()==before[i],('Unrelated object changed',i)
for p in proofs:
 basis=np.load(p['proposal']);native_ao_mesh.verify(source_objects[p['renderer_id']],objects[p['target_mesh_id']],basis,basis['ao_uv'],p)
for i,p in colliders.items():assert objects[i].read_typetree()['m_Mesh']==p and objects[i].get_raw_data()==before[i]
for row in materials:
 bt=copy.deepcopy(orig[row['id']].read_typetree());at=copy.deepcopy(objects[row['id']].read_typetree());at['m_Shader']=bt['m_Shader'];p=at['m_SavedProperties'];p['m_TexEnvs']=[(k,v) for k,v in p['m_TexEnvs'] if k!='_GeometryAOMap'];p['m_Floats']=[(k,v) for k,v in p['m_Floats'] if k!='_GeometryAOStrength'];assert bt==at
for pair in native_paint_contract:
 a=objects[pair['original']].read_typetree();b=objects[pair['substitute']].read_typetree();assert dict(a['m_SavedProperties']['m_TexEnvs'])['_GeometryAOMap']==dict(b['m_SavedProperties']['m_TexEnvs'])['_GeometryAOMap']
(dest/'NOT_FOR_INSTALL.txt').write_text('STAGED AO candidate. Requires matched export review and game acceptance. Do not install or upload. Accepted beta/install unchanged.\n')
report=dict(status='exported_visual_only_requires_GPU_pose_LOD_and_independent_review',baseline=inv['baseline'],baseline_sha256=inv['sha256'],baseline_crc=crc(base),candidate=str(file),candidate_sha256=sha(file),candidate_crc=crc(delivered),bytes=file.stat().st_size,baseline_bytes=Path(inv['baseline']).stat().st_size,added_ids=added,changed_ids=sorted(changed),all_undeclared_objects_byte_identical=True,all_MeshColliders_and_their_original_meshes_untouched=True,meshes=proofs,proxy_equivalent_visuals=proxy,native_paint_AO_contract=native_paint_contract,materials=materials,textures=textureproof,texture_bytes=sum(t['bytes'] for t in textureproof),runtime_sha256=sha(package/'Wardale5ATPaints.dll'))
(dest/'candidate-receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ['meshes','materials','added_ids','changed_ids','proxy_equivalent_visuals','native_paint_AO_contract']},indent=2))
(D/'gpu-sample-points.json').write_text(json.dumps(dict(points=gpu_points),indent=2))
