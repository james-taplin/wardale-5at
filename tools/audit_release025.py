"""Seal the radio/catalogue presentation patch against the installed 0.2.4 baseline."""
from pathlib import Path
import collections,hashlib,json,re,sys
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release025_single_vehicle_entries';PACK=OUT/'Wardale 5AT'
BASE=ROOT/'build_out/release024_fire_window_fuel_cut_v3/Wardale 5AT'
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
def component_inventory(env,class_name):
 rows=collections.defaultdict(set)
 for o in env.objects:
  if o.type.name!='MonoBehaviour' or o.read().m_Script.read().m_ClassName!=class_name:continue
  d=o.read_typetree();name=o.read().m_GameObject.read().m_Name
  rows[name].add(digest(norm(d,o)))
 return dict(rows)
def transforms(env):
 rows=collections.defaultdict(set)
 for o in env.objects:
  if o.type.name!='Transform':continue
  name=o.read().m_GameObject.read().m_Name;d=o.read_typetree()
  rows[name].add(digest({k:d[k] for k in ('m_LocalPosition','m_LocalRotation','m_LocalScale')}))
 return dict(rows)
def assets(env,class_name):
 return {o.read_typetree()['id']:o for o in env.objects if o.type.name=='MonoBehaviour' and o.read().m_Script.read().m_ClassName==class_name}

old=UnityPy.load(str(BASE/'ccl_bundle'));new=UnityPy.load(str(PACK/'ccl_bundle'))
for kind in ('Mesh','Texture2D','AnimationClip'):check(inventory(old,kind)==inventory(new,kind),'All unique '+kind+' datasets unchanged from 0.2.4')
check(definitions(old)==definitions(new),'All native simulation definitions, serialized JSON, execution order and connections preserved')
for kind in ('IndicatorPortReaderProxy','IndicatorEmissionProxy','IndicatorModelChangerProxy'):
 check(component_inventory(old,kind)==component_inventory(new,kind),'Existing '+kind+' bindings preserved')
old_variants=assets(old,'CustomCarVariant');new_variants=assets(new,'CustomCarVariant')
check(set(old_variants)=={'PROTO5AT','PROTO5AT_DVRT','PROTO5AT_tender','PROTO5AT_tender_DVRT'},'0.2.4 baseline has four registered vehicle variants')
check(set(new_variants)=={'PROTO5AT','PROTO5AT_tender'},'0.2.5 has exactly the original engine/tender variant IDs')
old_types=assets(old,'CustomCarType');new_types=assets(new,'CustomCarType')
check(set(old_types)==set(new_types)=={'PROTO5AT','PROTO5AT_tender'},'Parent vehicle type IDs retained')
for id,o in new_variants.items():
 d=o.read_typetree();name='Wardale 5AT Tender' if 'tender' in id else 'Wardale 5AT'
 check(any(row['Value']==name for row in json.loads(d['NameTranslationJson'])),id+' correct vehicle name')
 check(norm(d,o)==norm(old_variants[id].read_typetree(),old_variants[id]),id+' entire canonical variant definition unchanged')
 check(bool(d['CatalogPage']['m_PathID']),id+' retains its original catalogue page')
for id,o in new_types.items():
 d=o.read_typetree();before=old_types[id].read_typetree();check(len(d['liveries'])==1,id+' one registered livery')
 d.pop('liveries');before.pop('liveries');check(norm(d,o)==norm(before,old_types[id]),id+' parent definition unchanged apart from duplicate-livery removal')
check(sum(bool(o.read_typetree()['CatalogPage']['m_PathID']) for o in new_variants.values())==2,'Exactly two exported catalogue registrations')
# Native radio enumerates the registered variants; no added runtime hook is needed.
for env,label in [(old,'baseline'),(new,'release')]:
 rows=collections.defaultdict(set)
 for o in env.objects:
  if o.type.name!='Transform':continue
  t=o.read();name=t.m_GameObject.read().m_Name
  if name.startswith('Control ') or name=='Sealed fire viewing window':
   d=o.read_typetree();rows[name].add(digest({k:d[k] for k in ('m_LocalPosition','m_LocalRotation','m_LocalScale')}))
 if label=='baseline':positions=rows
 else:check(positions==rows,'All physical controls and sealed fire window retain their 0.2.4 positions/rotations/scales')
usage=json.loads((ROOT/'reference/cp47_before_livery_grouping/saved_5at_variant_usage.json').read_text())
check(bool(usage) and all(set(row['vehicles'])<={'PROTO5AT','PROTO5AT_tender'} for row in usage),'Every 5AT vehicle found in existing JSON saves uses the retained canonical IDs')
for folder,row in json.loads((ROOT/'reference/cp47_before_livery_grouping/untouched_packages.json').read_text()).items():
 p=Path(folder);check(p.exists()==row['exists'] and {str(f.relative_to(p)):sha(f) for f in p.rglob('*') if f.is_file()}==row['files'],'Separate package untouched: '+folder)
for source,target in [(ROOT/'unity_src/Editor',ROOT/'PROTO 5AT/Assets/5AT/Editor'),(ROOT/'unity_src/Shaders',ROOT/'PROTO 5AT/Assets/5AT/Shaders')]:
 for p in source.iterdir():
  if p.suffix in ('.cs','.shader'):check(sha(p)==sha(target/p.name),'Canonical/project source synchronized: '+p.name)
info=json.loads((PACK/'Info.json').read_text(encoding='utf-8-sig'))
check(info['Id']=='PROTO5AT' and info['Version']=='0.2.5' and info['Requirements']==['DVCustomCarLoader'],'Stable CCL-only pack identity and version')
check(not info.get('AssemblyName') and not info.get('EntryMethod'),'No runtime radio/helper DLL entry point')
counts={}
for file,pattern,key in [('validation.txt',r'TOTAL (\d+) checks; 0 failures','build'),('catalogue-checks.txt',r'Checks: (\d+); exit code: 0','catalogue'),('base-livery-checks.txt',r'Checks: (\d+); exit code: 0','nativeLiveries')]:
 t=(OUT/file).read_text();m=re.search(pattern,t);check(bool(m) and '\nFAIL ' not in t,'Passing '+key+' gate');counts[key]=int(m[1])
t=(ROOT/'build_out/cp47_single_vehicle_entries/checks.txt').read_text();m=re.search(r'Checks: (\d+); exit code: 0',t)
check(bool(m) and '\nFAIL ' not in t,'Passing old-defect reproduction and actual CCL variant mapping checks');counts['singleVehicle']=int(m[1]);(OUT/'single-vehicle-checks.txt').write_text(t)
names=['ccl_bundle','ccl_bundle.manifest','Info.json','Wardale 5AT','Wardale 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']
check(sorted(p.name for p in PACK.iterdir())==sorted(names),'Exactly nine CCL-only pack files; no added DLL')
result=dict(version='0.2.5',bundleSha256=sha(PACK/'ccl_bundle'),baselineBundleSha256=sha(BASE/'ccl_bundle'),failures=0,exportSourceChecks=len(checks),checks=checks,spawnRadioEntries=['Wardale 5AT','Wardale 5AT Tender'],catalogueRegistrations=2,canonicalSavedIdsRetained=True,duplicateVariantIdsRemoved=['PROTO5AT_DVRT','PROTO5AT_tender_DVRT'],savedDuplicateVehiclesFound=0,repaintCommandChanged=False,physicsChanged=False,controlsMoved=False,runtimeDllAdded=False,inGameAcceptance='Next launch must confirm the two radio/catalogue entries and existing repaint command; released variants passed native CCL mapping, but a running train-world menu was not exercised',**counts)
(OUT/'release-validation.json').write_text(json.dumps(result,indent=2));(OUT/'review_identity.json').write_text(json.dumps(dict(version='0.2.5',bundle=str(PACK/'ccl_bundle'),sha256=result['bundleSha256']),indent=2))
(OUT/'release_manifest.json').write_text(json.dumps(dict(version='0.2.5',files=[dict(name=n,sha256=sha(PACK/n)) for n in names]),indent=2))
print(f'PASS {len(checks)} export/source checks; {counts}; bundle {result["bundleSha256"]}')
