"""Bind native DM3 glass and materials through supported CCL grabbers.

Only authoring placeholders are retained in the payload; native game assets
are resolved by CCL on import. No native textures/shaders or runtime DLL added.
"""
from pathlib import Path
import argparse, copy, hashlib, json, shutil, sys, zlib
import numpy as np

R=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
ref=lambda i:dict(m_FileID=0,m_PathID=i)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def qmul(a,b):
 return np.r_[a[3]*b[:3]+b[3]*a[:3]+np.cross(a[:3],b[:3]),a[3]*b[3]-np.dot(a[:3],b[:3])]

def qapply(q,v):
 return v+2*np.cross(q[:3],np.cross(q[:3],v)+q[3]*v)

def qmatrix(q):
 return np.stack([qapply(q,np.eye(3)[j])for j in range(3)],axis=1)

def matrixq(m):
 # Robust rotation-matrix conversion; adapted from the standard trace method.
 k=np.array([[m[0,0]-m[1,1]-m[2,2],m[1,0]+m[0,1],m[2,0]+m[0,2],m[2,1]-m[1,2]],
             [m[1,0]+m[0,1],m[1,1]-m[0,0]-m[2,2],m[2,1]+m[1,2],m[0,2]-m[2,0]],
             [m[2,0]+m[0,2],m[2,1]+m[1,2],m[2,2]-m[0,0]-m[1,1],m[1,0]-m[0,1]],
             [m[2,1]-m[1,2],m[0,2]-m[2,0],m[1,0]-m[0,1],m.trace()]])/3
 _,vectors=np.linalg.eigh(k);q=vectors[:,-1];return q if q[3]>=0 else -q


def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--geometry',type=Path);a=p.parse_args()
 assert not a.out.exists(),'Refuse to overwrite a staging output'
 E=UnityPy.load(str(a.source/'ccl_bundle'));O={x.path_id:x for x in E.objects};F=next(iter(O.values())).assets_file
 S=UnityPy.load(str(R/'reference/cp106_artwork/native_lenses/artwork106_native_lens_support'));SO={x.path_id:x for x in S.objects}
 C={};before={i:x.get_raw_data() for i,x in O.items()};changed=set();added=[]
 def t(i):
  if i not in C:C[i]=O[i].read_typetree()
  return C[i]
 def cls(v,objects=O):
  s=v.get('m_Script',{}).get('m_PathID');return objects[s].read_typetree().get('m_ClassName','') if s else ''
 def save(i,v):O[i].save_typetree(v);C[i]=v;changed.add(i)
 def typ(template):
  source=template.serialized_type
  for j,v in enumerate(F.types):
   if (v.class_id,v.script_id,v.old_type_hash)==(source.class_id,source.script_id,source.old_type_hash):return j,v
  v=copy.copy(source)
  if v.script_type_index>=0:
   s=copy.deepcopy(template.assets_file.script_types[v.script_type_index]);assert s.local_serialized_file_index==0
   assert s.local_identifier_in_file in O,'Install MonoScript before its new serialized type'
   index=next((j for j,x in enumerate(F.script_types) if x.local_identifier_in_file==s.local_identifier_in_file and x.local_serialized_file_index==0),None)
   if index is None:index=len(F.script_types);F.script_types.append(s)
   v.script_type_index=index
  F.types.append(v);return len(F.types)-1,v
 def new(label,template,v,explicit=None):
  i=explicit or int.from_bytes(hashlib.sha256(('5AT/DM3Lens106/'+label).encode()).digest()[:8],'little',signed=True);assert i and i not in O
  x=copy.copy(template);x.path_id=i;x.data=None;x.type_id,x.serialized_type=typ(template);x.assets_file=F;x.save_typetree(v);F.objects[i]=x;O[i]=x;C[i]=v;added.append(i);return i
 prototypes={cls(x.read_typetree(),SO):x for x in SO.values() if x.type.name=='MonoBehaviour'}
 for name in ['MaterialGrabber','MaterialGrabberRenderer','MeshGrabberFilter']:
  prototype=prototypes[name];script=prototype.read_typetree()['m_Script']['m_PathID']
  if script not in O:new(name+'/script',SO[script],SO[script].read_typetree(),script)
  else:assert t(script)['m_ClassName']==name
 def attach(go,name,label,**fields):
  proto=prototypes[name];v=copy.deepcopy(proto.read_typetree());v['m_GameObject']=ref(go);v.update(fields)
  i=new(label,proto,v);g=copy.deepcopy(t(go));g['m_Component'].append(dict(component=ref(i)));save(go,g);return i
 materials={i:t(i)['m_Name'] for i,x in O.items() if x.type.name=='Material'}
 heads={i:t(i) for i,x in O.items() if x.type.name=='MonoBehaviour' and cls(t(i))=='HeadlightProxy'}
 records=[]
 for i,v in heads.items():
  red=materials[v['emissionMaterialLit']['m_PathID']]=='lens_red'
  assert materials[v['emissionMaterialLit']['m_PathID']] in ['lens_white','lens_red']
  replacements=copy.deepcopy(prototypes['MaterialGrabber'].read_typetree()['Replacements'])
  for row in replacements:row['ReplacementName']='headlights'+('_red' if red else '')+('_lit' if row['FieldName']=='emissionMaterialLit' else '')
  attach(v['m_GameObject']['m_PathID'],'MaterialGrabber',str(i)+'/fields',ScriptToAffect=ref(i),Replacements=replacements,_json=json.dumps([{**r,'IsArray':bool(r['IsArray'])}for r in replacements],separators=(',',':')))
  records.append(dict(headlight=i,red=red,renderer=v['headlightRenderer']['m_PathID']))
 # External lamp lenses only. Cab/CUBBY lenses continue using their own materials.
 renderers=[i for i,x in O.items() if x.type.name=='MeshRenderer' and (t(t(i)['m_GameObject']['m_PathID'])['m_Name']=='Lens' or t(t(i)['m_GameObject']['m_PathID'])['m_Name'].startswith('lamp_')) and
            any(materials.get(m['m_PathID']) in ['lens_white','lens_red','lens_unlit'] for m in t(i)['m_Materials'])]
 transforms={t(i)['m_GameObject']['m_PathID']:i for i,x in O.items() if x.type.name=='Transform'}
 original_transforms={i:copy.deepcopy(t(i))for i in transforms.values()};world_cache={}
 def world(i):
  if not i:return np.eye(4)
  if i not in world_cache:
   tr=original_transforms[i];q=np.array([tr['m_LocalRotation'][k]for k in 'xyzw']);q/=np.linalg.norm(q)
   m=np.eye(4);m[:3,:3]=qmatrix(q)@np.diag([tr['m_LocalScale'][k]for k in 'xyz']);m[:3,3]=[tr['m_LocalPosition'][k]for k in 'xyz'];world_cache[i]=world(tr['m_Father']['m_PathID'])@m
  return world_cache[i]
 mounts=json.loads((a.geometry/'geometry-manifest.json').read_text(encoding='utf-8-sig')).get('lamp_mounts',[])if a.geometry else []
 stock_center=np.array([-1.862645149230957e-7,3.091015577316284,3.300065517425537])
 stock_diameter=.12942378222942352
 converted=[]
 for rid in renderers:
  renderer=t(rid);go=renderer['m_GameObject']['m_PathID'];g=t(go);assert g['m_Name']=='Lens' or g['m_Name'].startswith('lamp_'),g['m_Name']
  red=materials[renderer['m_Materials'][0]['m_PathID']]=='lens_red' or '_red_' in g['m_Name']
  replacement=[dict(RendererIndex=0,ReplacementName='headlights_red' if red else 'headlights')]
  attach(go,'MaterialGrabberRenderer',str(rid)+'/renderer',RenderersToAffect=[ref(rid)],Replacements=replacement,_json=json.dumps(replacement,separators=(',',':')))
  mf=next(c['component']['m_PathID'] for c in g['m_Component'] if O[c['component']['m_PathID']].type.name=='MeshFilter')
  attach(go,'MeshGrabberFilter',str(rid)+'/mesh',Filter=ref(mf),ReplacementName='dm3_headlights_glass_red_F')
  # Existing lens placeholders are Y-axis cylinders; DM3 glass is Z-facing.
  # Convert only the optic basis; lamp/beam roots are deliberately untouched.
  # The normalized stock placement sits at the placeholder's centre.
  tid=transforms[go];tr=copy.deepcopy(t(tid));mesh=t(t(mf)['m_Mesh']['m_PathID']);bounds=mesh['m_LocalAABB']
  center=np.array([bounds['m_Center'][k]for k in 'xyz']);extent=np.array([bounds['m_Extent'][k]for k in 'xyz'])
  assert extent[1]<min(extent[0],extent[2]),('Expected original Y-axis lens cylinder',rid,bounds)
  oldscale=np.array([tr['m_LocalScale'][k]for k in 'xyz']);oldrot=np.array([tr['m_LocalRotation'][k]for k in 'xyzw']);oldrot/=np.linalg.norm(oldrot)
  oldpos=np.array([tr['m_LocalPosition'][k]for k in 'xyz']);wanted=oldpos+qapply(oldrot,oldscale*center)
  # Cylinder front is -Y: existing source rotation maps it to lamp forward.
  q=qmul(oldrot,np.array([2**-.5,0.,0.,2**-.5]))
  scale=np.array([extent[0]*2,extent[2]*2,(extent[0]+extent[2])])/stock_diameter*oldscale[[0,2,1]]
  names=[];cursor=tid
  while cursor:
   tv=original_transforms[cursor];names.append(t(tv['m_GameObject']['m_PathID'])['m_Name']);cursor=tv['m_Father']['m_PathID']
  front=any('lamp_F_' in n for n in names)
  parent=world(tr['m_Father']['m_PathID'])
  # Imported FBX and active runtime optics use different parent bases. Prove
  # forward/back facing in root space instead of assuming the same local sign.
  direction=parent[:3,:3]@qapply(q,np.array([0.,0.,1.]))
  if direction[2]*(1 if front else -1)<0:q=qmul(q,np.array([0.,1.,0.,0.]))
  pos=wanted-qapply(q,stock_center*scale)
  mount=next((m for m in mounts if any(n.replace('_red_','_white_').endswith(m['name'])for n in names)),None)
  if mount:
   normal=np.array([mount['outward_normal'][k]for k in 'xyz']);normal/=np.linalg.norm(normal)
   horizontal=np.array([mount['horizontal_axis'][k]for k in 'xyz']);vertical=np.array([mount['vertical_axis'][k]for k in 'xyz'])
   dims=np.array([mount['aperture_diameter'][k]for k in 'xy']);s=np.array([dims[0],dims[1],float(dims.mean())])/stock_diameter
   basis=np.stack([horizontal,vertical,normal],axis=1);local_basis=np.linalg.inv(parent[:3,:3])@basis@np.diag(s)
   scale=np.linalg.norm(local_basis,axis=0);rotation=local_basis/scale
   assert np.allclose(rotation.T@rotation,np.eye(3),atol=1e-5)and np.linalg.det(rotation)>0,'Non-rigid optic parent requires explicit decomposition'
   q=matrixq(rotation)
   active=rid in {v['headlightRenderer']['m_PathID']for v in heads.values()}
   if 'glass_front_centre' in mount:
    front_centre=np.array([mount['glass_front_centre'][k]for k in 'xyz']);recess=0. if active else .006
   else:
    front_centre=np.array([mount['root_centre'][k]for k in 'xyz']);recess=.005 if active else .011
   target=front_centre-normal*(recess+.0062743425*s[2])
   target_local=(np.linalg.inv(parent)@np.r_[target,1])[:3];pos=target_local-qapply(q,stock_center*scale)
  tr['m_LocalRotation']=dict(zip('xyzw',map(float,q)));tr['m_LocalPosition']=dict(zip('xyz',map(float,pos)));tr['m_LocalScale']=dict(zip('xyz',map(float,scale)));save(tid,tr)
  actual_normal=parent[:3,:3]@qapply(q,np.array([0.,0.,1.]));actual_normal/=np.linalg.norm(actual_normal)
  assert actual_normal[2]*(1 if front else -1)>.5,('Optic facing into vehicle',rid,actual_normal)
  converted.append(dict(renderer=rid,filter=mf,transform=tid,name=g['m_Name'],fitted_mount=mount['name']if mount else None,root_outward_normal=actual_normal.tolist(),local_diameter_x=float(stock_diameter*scale[0]),local_diameter_y=float(stock_diameter*scale[1]),native_mesh='dm3_headlights_glass_red_F'))
 ab=next(i for i,x in O.items() if x.type.name=='AssetBundle');v=copy.deepcopy(t(ab));v['m_PreloadTable'].extend(ref(i)for i in added);assert len(v['m_Container'])==1;v['m_Container'][0][1]['preloadSize']=len(v['m_PreloadTable']);save(ab,v)
 pack=a.out/'Wardale 5AT';shutil.copytree(a.source,pack);output=pack/'ccl_bundle';output.write_bytes(next(iter(E.files.values())).save(packer=(67,65)))
 V=UnityPy.load(str(output));VO={x.path_id:x for x in V.objects}
 for i,b in before.items():
  if i not in changed:assert VO[i].get_raw_data()==b,('Undeclared change',i)
  if O[i].type.name in ['Material','Texture2D','Shader','AudioClip','Mesh','BoxCollider','MeshCollider','AnimationClip']:assert VO[i].get_raw_data()==b,('Protected asset changed',i)
 for i in added:assert VO[i].read_typetree()==t(i),('New type serialization failed',i)
 crc=0
 for f in next(iter(V.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader')else f.bytes,crc)
 receipt=dict(status='native_DM3_bindings_staged_requires_editor_import_validation',source=str(a.source),source_sha256=sha(a.source/'ccl_bundle'),candidate=str(output),candidate_sha256=sha(output),candidate_crc=crc,heads=records,lenses=converted,changed_ids=sorted(changed-set(added)),added_ids=added,native_textures_or_shaders_added=False,new_runtime_dll=False)
 (a.out/'lens-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({k:receipt[k]for k in ['status','candidate','candidate_sha256','candidate_crc']}))

if __name__=='__main__':main()
