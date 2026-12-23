"""Seal focused cab geometry against installed 0.2.6, preserving texture and simulation data."""
from pathlib import Path
import collections,hashlib,json,re,sys
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release027_cab_joints';PACK=OUT/'Wardale 5AT'
BASE=ROOT/'build_out/release026_career_integration_final/Wardale 5AT'
sys.path.insert(0,str(ROOT/'tools/asset_reader'));import UnityPy

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,default=lambda b:{'bytes':bytes(b).hex()}).encode()).hexdigest()
checks=[]
def check(ok,label):
 checks.append(dict(passed=bool(ok),check=label))
 if not ok:raise AssertionError(label)
def norm(v,obj):
 if isinstance(v,dict):
  if set(v)=={'m_FileID','m_PathID'}:
   target=obj.assets_file.objects.get(v['m_PathID']) if not v['m_FileID'] else None
   if target:
    d=target.read_typetree();return dict(type=target.type.name,name=d.get('ID') or d.get('id') or d.get('m_Name') or (target.read().m_GameObject.read().m_Name if hasattr(target.read(),'m_GameObject') else ''))
   return dict(external=v['m_FileID'],null=not v['m_PathID'])
  return {k:norm(json.loads(x),obj) if k.lower().endswith('json') and isinstance(x,str) and x else norm(x,obj) for k,x in v.items() if k not in ('m_GameObject','m_Script')}
 if isinstance(v,list):return [norm(x,obj) for x in v]
 return v
def inventory(env,kind):
 rows=collections.defaultdict(set)
 for o in env.objects:
  if o.type.name!=kind:continue
  d=o.read_typetree()
  if kind=='Texture2D':p=dict(width=d['m_Width'],height=d['m_Height'],format=d['m_TextureFormat'],color=d.get('m_ColorSpace'),data=hashlib.sha256(o.read().get_image_data()).hexdigest())
  elif kind=='Mesh':p={k:d.get(k) for k in ('m_VertexData','m_IndexBuffer','m_SubMeshes')}
  else:p=d
  rows[d['m_Name']].add(digest(p))
 return dict(rows)
def definitions(env):
 rows=collections.defaultdict(set)
 for o in env.objects:
  if o.type.name!='MonoBehaviour':continue
  d=o.read_typetree()
  if 'ID' not in d and 'executionOrder' not in d:continue
  rows[(o.read().m_Script.read().m_ClassName,d.get('ID','connections'))].add(digest(norm(d,o)))
 return dict(rows)
def components(env,class_name):
 rows=collections.defaultdict(set)
 for o in env.objects:
  if o.type.name!='MonoBehaviour' or o.read().m_Script.read().m_ClassName!=class_name:continue
  rows[o.read().m_GameObject.read().m_Name].add(digest(norm(o.read_typetree(),o)))
 return dict(rows)
def transforms(env):
 rows=collections.defaultdict(set)
 for o in env.objects:
  if o.type.name!='Transform':continue
  d=o.read_typetree();rows[o.read().m_GameObject.read().m_Name].add(digest({k:d[k] for k in ('m_LocalPosition','m_LocalRotation','m_LocalScale')}))
 return dict(rows)
def assets(env,class_name):
 return {o.read_typetree()['id']:o for o in env.objects if o.type.name=='MonoBehaviour' and o.read().m_Script.read().m_ClassName==class_name}
def named_assets(env,class_name):
 return {o.read_typetree()['m_Name']:o for o in env.objects if o.type.name=='MonoBehaviour' and o.read().m_Script.read().m_ClassName==class_name}

from UnityPy.helpers.MeshHelper import MeshHandler
old=UnityPy.load(str(BASE/'ccl_bundle'));new=UnityPy.load(str(PACK/'ccl_bundle'))
for kind in ('Texture2D','AnimationClip'):check(inventory(old,kind)==inventory(new,kind),'All '+kind+' datasets unchanged from 0.2.6')
check(definitions(old)==definitions(new),'All native simulation definitions, JSON, order and connections unchanged')
for kind in ('IndicatorPortReaderProxy','IndicatorEmissionProxy','IndicatorModelChangerProxy'):
 check(components(old,kind)==components(new,kind),kind+' bindings unchanged')
def meshmap(env):
 return {re.sub(r'_model_polish$','',o.read_typetree()['m_Name']):o for o in env.objects if o.type.name=='Mesh'}
before=meshmap(old);after=meshmap(new)
check(set(before)==set(after),'All original mesh identities retained after derived-mesh naming')
allowed={'cab_instrument_art'}|{part+suffix for part in ('boiler','chassis_R','chassis_L') for suffix in ('','_LOD1','_LOD2')}
changed=[]
for name,o in after.items():
 pre=before[name];d=o.read_typetree();pd=pre.read_typetree()
 same=all(d.get(k)==pd.get(k) for k in ('m_VertexData','m_IndexBuffer','m_SubMeshes'))
 if same:continue
 check(name in allowed,'Mesh change restricted to requested joints/plaque: '+name);changed.append(name)
 a=MeshHandler(o.read());a.process();b=MeshHandler(pre.read());b.process()
 check(a.m_VertexCount==b.m_VertexCount and len(d['m_SubMeshes'])==len(pd['m_SubMeshes']),name+' vertex/material-slot count retained')
 check(all(getattr(a,'m_UV'+str(i))==getattr(b,'m_UV'+str(i)) for i in range(8)),name+' all UV channels exactly retained')
 check(a.m_Normals==b.m_Normals,name+' authored normals retained')
 if name=='cab_instrument_art':
  check(len(a.m_IndexBuffer)==len(b.m_IndexBuffer)-6 and a.m_Vertices==b.m_Vertices,'Only two ignition plaque faces removed; other artwork positions unchanged')
 else:check(a.m_IndexBuffer==b.m_IndexBuffer,name+' triangles/material assignments retained')
check(set(changed)==allowed,'Exactly nine joint meshes and the ignition plaque mesh changed')
old_trans=transforms(old);new_trans=transforms(new)
for values in (old_trans,new_trans):values.pop('Sealed fire viewing window')
check(old_trans==new_trans,'Every other transform unchanged, including all firing controls')
windows=[o.read_typetree() for o in new.objects if o.type.name=='Transform' and o.read().m_GameObject.read().m_Name=='Sealed fire viewing window']
check(len(windows)==2 and all(abs(d['m_LocalPosition']['x'])<1e-6 and abs(d['m_LocalPosition']['y']-1.94)<1e-6 and abs(d['m_LocalPosition']['z']+2.733)<1e-6 for d in windows),'Both live and render-only windows seat against the backhead at unchanged height')
for cls in ('CustomCarType','CustomCarVariant'):
 a=assets(new,cls);b=assets(old,cls)
 check(set(a)==set(b)=={'PROTO5AT','PROTO5AT_tender'},cls+' retains only two canonical vehicle IDs')
 for id,o in a.items():check(norm(o.read_typetree(),o)==norm(b[id].read_typetree(),b[id]),id+' '+cls+' complete definition preserved (licence/prices/spawns/trainset/physics)')
for cls in ('CatalogPage','Material'):
 if cls=='Material':
  a={o.read_typetree()['m_Name']:digest(norm(o.read_typetree(),o)) for o in new.objects if o.type.name==cls};b={o.read_typetree()['m_Name']:digest(norm(o.read_typetree(),o)) for o in old.objects if o.type.name==cls}
 else:
  a={k:digest(norm(o.read_typetree(),o)) for k,o in named_assets(new,cls).items()};b={k:digest(norm(o.read_typetree(),o)) for k,o in named_assets(old,cls).items()}
 check(a==b,cls+' complete data preserved')
for source,target in [(ROOT/'unity_src/Editor',ROOT/'PROTO 5AT/Assets/5AT/Editor'),(ROOT/'unity_src/Shaders',ROOT/'PROTO 5AT/Assets/5AT/Shaders')]:
 for p in source.iterdir():
  if p.suffix in ('.cs','.shader'):check(sha(p)==sha(target/p.name),'Canonical/project synchronized: '+p.name)
snapshot=json.loads((ROOT/'reference/cp49_before_cab_joints/packages_before_build.json').read_text(encoding='utf-8'))
concurrent=[]
for folder,row in snapshot.items():
 p=Path(folder);actual={str(f.relative_to(p)):sha(f) for f in p.rglob('*') if f.is_file()};same=p.exists()==row['exists'] and actual==row['files']
 if p.name=='PROTO 5AT':check(same,'Running game installation remains exactly 0.2.6')
 elif same:check(True,'Separate package preserved: '+folder)
 else:concurrent.append(dict(path=folder,changedFiles=sorted(k for k in set(actual)|set(row['files']) if actual.get(k)!=row['files'].get(k))))
info=json.loads((PACK/'Info.json').read_text(encoding='utf-8-sig'))
check(info['Id']=='PROTO5AT' and info['Version']=='0.2.7' and info['Requirements']==['DVCustomCarLoader','DVCustomLicenses'],'Same native dependencies/ID, version 0.2.7')
check(not info.get('AssemblyName') and not info.get('EntryMethod'),'No runtime helper assembly')
check((PACK/'License/license.json').read_bytes()==(BASE/'License/license.json').read_bytes(),'75,000 licence definition unchanged')
names=['ccl_bundle','ccl_bundle.manifest','Info.json','Wardale 5AT','Wardale 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','License/license.json']
check(sorted(p.relative_to(PACK).as_posix() for p in PACK.rglob('*') if p.is_file())==sorted(names),'Exactly ten pack files, no artwork or DLL')
for name in ['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:check(sha(ROOT/name)==sha(PACK/name),'Source/pack document synchronized: '+name)
counts={}
for file,pattern,key in [('validation.txt',r'TOTAL (\d+) checks; 0 failures','build'),('catalogue-checks.txt',r'Checks: (\d+); exit code: 0','catalogue'),('base-livery-checks.txt',r'Checks: (\d+); exit code: 0','nativeLiveries'),('career-checks.txt',r'Checks: (\d+); exit code: 0','career')]:
 t=(OUT/file).read_text(encoding='utf-8');m=re.search(pattern,t);check(bool(m) and '\nFAIL ' not in t,'Passing '+key+' gate');counts[key]=int(m[1])
for folder,key in [('cp49_cab_joints_baseline_corrected','baseline'),('cp49_cab_joints_acceptance','cabJoints')]:
 t=(ROOT/'renders'/folder/'checks.txt').read_text(encoding='utf-8');m=re.search(r'Checks: (\d+); exit code: 0',t);check(bool(m) and '\nFAIL ' not in t,'Passing '+key+' joint/collision/UV gate');counts[key]=int(m[1]);(OUT/(key+'-checks.txt')).write_text(t,encoding='utf-8')
result=dict(version='0.2.7',deploymentState='staged; game running, installed 0.2.6 unchanged',bundleSha256=sha(PACK/'ccl_bundle'),baselineBundleSha256=sha(BASE/'ccl_bundle'),failures=0,exportSourceChecks=len(checks),checks=checks,changedMeshes=sorted(changed),existingTexturesChanged=False,uvChanged=False,controlsMoved=False,fireWindowMoved=True,physicsChanged=False,runtimeDllAdded=False,repaintCommandChanged=False,licensePrice=75000,consistPrice=200000,passengerTracksUsed=False,spawnRadioEntries=['Wardale 5AT','Wardale 5AT Tender'],catalogueRegistrations=2,concurrentPackageChanges=concurrent,inGameAcceptance='Next launch must confirm cab/frame/backhead seams, seated animated window and missing ignition plaque from the reported viewpoints; career and prior FUEL CUT acceptance remain pending',**counts)
(OUT/'release-validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
(OUT/'review_identity.json').write_text(json.dumps(dict(version='0.2.7',deploymentState='staged',bundle=str(PACK/'ccl_bundle'),sha256=result['bundleSha256']),indent=2),encoding='utf-8')
(OUT/'release_manifest.json').write_text(json.dumps(dict(version='0.2.7',deploymentState='staged',files=[dict(name=n,sha256=sha(PACK/n)) for n in names]),indent=2),encoding='utf-8')
print(f'PASS {len(checks)} export/source checks; {counts}; changed meshes {len(changed)}; bundle {result["bundleSha256"]}; not installed.')

