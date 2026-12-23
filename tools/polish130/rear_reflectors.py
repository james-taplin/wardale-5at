from pathlib import Path
import sys,json,copy,hashlib,shutil,zlib,numpy as np
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'tools/artwork112'),str(R/'tools/asset_reader')];from paint_export import extract
import UnityPy
ref=lambda i:dict(m_FileID=0,m_PathID=i)
src=R/'build_out/polish130_final';out=R/'build_out/polish130_complete';assert not out.exists();E,O,T,tr,world,filters,_=extract(src/'Wardale 5AT/ccl_bundle');before={i:x.get_raw_data()for i,x in O.items()};asset=next(iter(O.values())).assets_file;added=[];changed=set();proof=[]
material=next(i for i,x in O.items()if x.type.name=='Material'and T(i).get('m_Name')=='Polish_steel_dark');assert material==-3104822613706360764
rows=[(i,T(i)['m_GameObject']['m_PathID'])for i,x in O.items()if x.type.name=='MeshRenderer'and T(T(i)['m_GameObject']['m_PathID']).get('m_Name','').startswith('lamp_T_')];assert len(rows)==6

def new(label,template,tree):
 i=int.from_bytes(hashlib.sha256(('5AT rear reflector130/'+label).encode()).digest()[:8],'little',signed=True);assert i not in O;x=copy.copy(O[template]);x.path_id=i;x.data=None;x.assets_file=asset;x.save_typetree(tree);O[i]=x;asset.objects[i]=x;added.append(i);return i
for rid,go in rows:
 name=T(go)['m_Name'];tid=tr[go];fid,mid=filters[go];parent=T(tid)['m_Father']['m_PathID'];grabber=next(q['component']['m_PathID']for q in T(go)['m_Component']if T(q['component']['m_PathID']).get('ReplacementName')=='dm3_headlights_glass_red_F');gt=copy.deepcopy(T(go));gt.update(m_Name='5AT dark silver reflector '+name,m_Component=[],m_IsActive=True);gid=new(name+' GO',go,gt)
 tt=copy.deepcopy(T(tid));tt.update(m_GameObject=ref(gid),m_Children=[])
 # Native rear lens faces world -Z. Offset backing2mm toward tender interior.
 delta=np.linalg.inv(world(parent)[:3,:3])@np.array([0,0,.002]);tt['m_LocalPosition']={k:tt['m_LocalPosition'][k]+float(delta[j])for j,k in enumerate('xyz')};nt=new(name+' transform',tid,tt)
 ft=copy.deepcopy(T(fid));ft['m_GameObject']=ref(gid);nf=new(name+' filter',fid,ft)
 rt=copy.deepcopy(T(rid));rt.update(m_GameObject=ref(gid),m_Enabled=True,m_Materials=[ref(material)],m_CastShadows=0);nr=new(name+' renderer',rid,rt)
 bt=copy.deepcopy(T(grabber));bt.update(m_GameObject=ref(gid),Filter=ref(nf));ng=new(name+' native mesh grabber',grabber,bt)
 gt['m_Component']=[dict(component=ref(i))for i in [nt,nf,nr,ng]];O[gid].save_typetree(gt)
 pt=copy.deepcopy(T(parent));pt['m_Children'].append(ref(nt));O[parent].save_typetree(pt);T(parent)['m_Children']=pt['m_Children'];changed.add(parent)
 proof.append(dict(lamp=name,renderer=nr,filter=nf,grabber=ng,material=material,native_mesh='dm3_headlights_glass_red_F',depth_behind_lens_m=.002,world_offset= [0,0,.002],existing_light_components_exact=True))
ab=next(i for i,x in O.items()if x.type.name=='AssetBundle');bt=copy.deepcopy(T(ab));bt['m_PreloadTable'] += [ref(i)for i in added];bt['m_Container'][0][1]['preloadSize']=len(bt['m_PreloadTable']);O[ab].save_typetree(bt);changed.add(ab)
shutil.copytree(src,out);dest=out/'Wardale 5AT/ccl_bundle';dest.write_bytes(next(iter(E.files.values())).save(packer=(67,65)));e=UnityPy.load(str(dest));o={x.path_id:x for x in e.objects};assert all(o[i].get_raw_data()==v for i,v in before.items()if i not in changed)
def check(t):
 if isinstance(t,dict):
  if set(t)=={'m_FileID','m_PathID'}and t['m_FileID']==0 and t['m_PathID']:assert t['m_PathID']in o
  else:
   for v in t.values():check(v)
 elif isinstance(t,(list,tuple)):
  for v in t:check(v)
for i in added+list(changed):check(o[i].read_typetree())
crc=0
for f in next(iter(e.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader')else f.bytes,crc)
sha=hashlib.sha256(dest.read_bytes()).hexdigest();prior=json.loads((src/'candidate-receipt.json').read_text());receipt={k:prior[k]for k in ['baseline','baseline_sha256']};receipt.update(candidate=str(dest),candidate_sha256=sha,candidate_crc=crc,status='contact_floor_AO_and_rear_reflector_correction_requires_validation',strength=1,geometry_meshes_changed=5,AO_textures_changed=1,rear_reflectors=6,original_controls_colliders_explosion_data_exact=True);(out/'candidate-receipt.json').write_text(json.dumps(receipt,indent=2));snap=json.loads((out/'serialization-snapshot.json').read_text());snap['candidate_sha256']=sha;(out/'serialization-snapshot.json').write_text(json.dumps(snap,indent=2));report=dict(status='native_visual_validation_pending',candidate_sha256=sha,source_sha256=prior['candidate_sha256'],material_id=material,material_name='Polish_steel_dark',new_objects=added,changed_existing=sorted(changed),proof=proof,all_other_objects_byte_exact=True,no_new_native_mesh_texture_shader_copied_into_bundle=True);(R/'reference/cp130_zfight/rear-reflector-receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
