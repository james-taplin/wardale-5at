"""Targeted visual-only derivative of accepted bundle. Does not install/zip."""
import copy,hashlib,json,sys,shutil,zlib
from pathlib import Path
import numpy as np
from PIL import Image
R=Path(r'B:\GitHub repo\ccl_5AT');P=R/'reference/cp100_geometry_ao';sys.path[:0]=[str(R/'tools/asset_reader'),str(Path(__file__).parent)]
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
d=json.loads((P/'geometry-inventory.json').read_text());c=json.loads((P/'pilot/charts.json').read_text());g=json.loads((P/'pilot/coverage.json').read_text());assert g['status'].startswith('passed')
assert sha(d['baseline'])==d['sha256']=='1b3d2a3bd57e764dcfadebe44a75c615488769531fe61ee29c521294665e8a08'
e=UnityPy.load(d['baseline']);o={x.path_id:x for x in e.objects};original=UnityPy.load(d['baseline']);orig={x.path_id:x for x in original.objects};before={i:hashlib.sha256(x.get_raw_data()).hexdigest() for i,x in o.items()};added=[];changed=set()
def new(label):
 i=int.from_bytes(hashlib.sha256(('5AT/AO100/pilot/'+label).encode()).digest()[:8],'little',signed=True);assert i and i not in o;added.append(i);return i
se=UnityPy.load(str(P/'support/ao100_support'));shaders={}
template=next(x for x in e.objects if x.type.name=='Shader')
for s in se.objects:
 if s.type.name!='Shader':continue
 t=s.read_typetree();name=t['m_ParsedForm']['m_Name']
 if not name.startswith('5AT/'):continue
 assert not t['m_NonModifiableTextures']
 for dep in t['m_Dependencies']:
  assert dep['m_FileID'] and s.assets_file.externals[dep['m_FileID']-1].path=='Resources/unity_builtin_extra'
  dep['m_FileID']=next(j+1 for j,v in enumerate(template.assets_file.externals) if v.path=='Resources/unity_builtin_extra')
 i=new(name);o[i]=clone(template,i,t);shaders[name]=i
assert len(shaders)==3
image=Image.open(P/'pilot/geometry_ao_linear.png').convert('RGBA');n=image.width;payload=[];im=image
while True:
 data,fmt=image_to_texture2d(im,TextureFormat.BC7);assert fmt==TextureFormat.BC7;payload.append(data)
 if im.width==1:break
 # AO is linear. Average in data space and retain white outside charts.
 a=np.asarray(im,dtype=np.float32);a=a.reshape(im.height//2,2,im.width//2,2,4).mean((1,3));im=Image.fromarray(np.rint(a).astype('uint8'),'RGBA')
tid=new('linear_green_texture');tt=next(x for x in e.objects if x.type.name=='Texture2D' and x.read_typetree().get('m_ColorSpace')==0);t=copy.deepcopy(tt.read_typetree());t.update(m_Name='5AT_geometry_AO_pilot_linear',m_Width=n,m_Height=n,m_MipCount=len(payload),m_CompleteImageSize=sum(map(len,payload)),m_TextureFormat=int(TextureFormat.BC7),m_ColorSpace=0,m_StreamData=dict(offset=0,size=0,path=''));t['image data']=b''.join(payload);t['m_TextureSettings'].update(m_FilterMode=2,m_Aniso=1,m_WrapU=1,m_WrapV=1,m_WrapW=1);o[tid]=clone(tt,tid,t)
proofs=[]
for row in c['rows']:
 mid=row['mesh_id'];basis=np.load(row['proposal']);proof=native_ao_mesh.apply(o[mid],orig[mid].read_typetree(),basis,basis['ao_uv']);changed.add(mid);proof.update(renderer_id=row['renderer_id'],renderer=row['path'],proposal=row['proposal']);proofs.append(proof)
material_rows=[]
mapping={'Standard':'5AT/Standard Geometry AO','5AT/Dry Interior':'5AT/Dry Interior Geometry AO','5AT/Matte Underframe':'5AT/Matte Underframe Geometry AO'}
for i,x in list(o.items()):
 if x.type.name!='Material':continue
 t=x.read_typetree();sp=orig.get(t['m_Shader']['m_PathID']);sn=sp.read_typetree().get('m_ParsedForm',{}).get('m_Name') if sp else None
 if sn not in mapping or dict(t['m_SavedProperties']['m_Floats']).get('_Mode',0)!=0:continue
 t['m_Shader']=dict(m_FileID=0,m_PathID=shaders[mapping[sn]]);t['m_SavedProperties']['m_TexEnvs'].append(('_GeometryAOMap',dict(m_Texture=dict(m_FileID=0,m_PathID=tid),m_Scale=dict(x=1.,y=1.),m_Offset=dict(x=0.,y=0.))))
 strength=.42 if sn=='5AT/Dry Interior' else .35;t['m_SavedProperties']['m_Floats'].append(('_GeometryAOStrength',strength));x.save_typetree(t);changed.add(i);material_rows.append(dict(id=i,name=t['m_Name'],before_shader=sn,after_shader=mapping[sn],strength=strength))
ab=next(x for x in e.objects if x.type.name=='AssetBundle');t=ab.read_typetree();assert len(t['m_Container'])==1;t['m_PreloadTable'].extend(dict(m_FileID=0,m_PathID=i) for i in added);t['m_Container'][0][1]['preloadSize']=len(t['m_PreloadTable']);ab.save_typetree(t);changed.add(ab.path_id)
dest=R/'build_out/ao100_pilot';dest.mkdir(exist_ok=True);package=dest/'Wardale 5AT';package.mkdir(exist_ok=True)
source=R/'build_out/release100_beta/Wardale 5AT'
for file in source.rglob('*'):
 if file.is_file() and file.name!='ccl_bundle':
  target=package/file.relative_to(source);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,target)
file=package/'ccl_bundle';file.write_bytes(next(iter(e.files.values())).save(packer=(67,65)));delivered=UnityPy.load(str(file));objects={x.path_id:x for x in delivered.objects};after={i:hashlib.sha256(x.get_raw_data()).hexdigest() for i,x in objects.items()};assert set(after)-set(before)==set(added);assert all(after[i]==before[i] for i in before if i not in changed)
for p in proofs:
 basis=np.load(p['proposal']);native_ao_mesh.verify(orig[p['mesh_id']],objects[p['mesh_id']],basis,basis['ao_uv'],p)
for row in material_rows:
 beforetree=copy.deepcopy(orig[row['id']].read_typetree());aftertree=copy.deepcopy(objects[row['id']].read_typetree());aftertree['m_Shader']=beforetree['m_Shader'];props=aftertree['m_SavedProperties'];props['m_TexEnvs']=[(k,v) for k,v in props['m_TexEnvs'] if k!='_GeometryAOMap'];props['m_Floats']=[(k,v) for k,v in props['m_Floats'] if k!='_GeometryAOStrength'];assert beforetree==aftertree
(dest/'NOT_FOR_INSTALL.txt').write_text('AO pilot only. Partial surface coverage. No release approval. Do not install or upload.\n')
report=dict(status='staged_partial_pilot_requires_native_gpu_and_visual_review',baseline=d['baseline'],baseline_sha256=d['sha256'],candidate=str(file),candidate_sha256=sha(file),baseline_crc=crc(original),candidate_crc=crc(delivered),added_ids=added,changed_ids=sorted(changed),all_undeclared_objects_byte_identical=True,meshes=proofs,materials=material_rows,texture_bytes=sum(map(len,payload)),mips=len(payload),linear_green=True,runtime_sha256=sha(package/'Wardale5ATPaints.dll'))
(dest/'pilot-receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ['meshes','materials','added_ids','changed_ids']},indent=2))
