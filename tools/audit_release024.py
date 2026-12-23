"""Compare the narrow fire-window/warning patch with sealed 0.2.3; seal release files."""
from pathlib import Path
import collections, hashlib, json, re, sys
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release024_fire_window_fuel_cut_v3';PACK=OUT/'Wardale 5AT'
BASE=ROOT/'build_out/release023_nose_labels_names/Wardale 5AT'
sys.path.insert(0,str(ROOT/'tools/asset_reader'))
import UnityPy
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,default=lambda b:{'bytes':bytes(b).hex()}).encode()).hexdigest()
checks=[]
def check(ok,label):
 checks.append(dict(passed=bool(ok),check=label))
 if not ok:raise AssertionError(label)
def norm(v,obj):
 if isinstance(v,dict):
  if set(v)=={'m_FileID','m_PathID'}:
   target=obj.assets_file.objects.get(v['m_PathID']) if not v['m_FileID'] else None
   if target:
    d=target.read_typetree();return dict(type=target.type.name,name=d.get('ID') or d.get('m_Name') or (target.read().m_GameObject.read().m_Name if hasattr(target.read(),'m_GameObject') else ''))
   return dict(external=v['m_FileID'],null=not v['m_PathID'])
  return {k:norm(json.loads(x),obj) if k.lower().endswith('json') and isinstance(x,str) and x else norm(x,obj) for k,x in v.items() if k not in ('m_GameObject','m_Script')}
 if isinstance(v,list):return [norm(x,obj) for x in v]
 return v
def inventory(env,kind):
 rows=collections.defaultdict(set)
 for obj in env.objects:
  if obj.type.name!=kind:continue
  d=obj.read_typetree()
  if kind=='Texture2D':payload=dict(width=d['m_Width'],height=d['m_Height'],format=d['m_TextureFormat'],color=d.get('m_ColorSpace'),data=hashlib.sha256(obj.read().get_image_data()).hexdigest())
  else:payload={k:d.get(k) for k in ('m_VertexData','m_IndexBuffer','m_SubMeshes')}
  rows[d['m_Name']].add(digest(payload))
 return {k:sorted(v) for k,v in rows.items()}
def definitions(env):
 rows=collections.defaultdict(set)
 for obj in env.objects:
  if obj.type.name!='MonoBehaviour':continue
  d=obj.read_typetree()
  if 'ID' not in d and 'executionOrder' not in d:continue
  if d.get('ID','').startswith('fiveATFireView'):continue
  name=obj.read().m_Script.read().m_ClassName
  if 'executionOrder' in d:
   d['executionOrder']=[p for p in d['executionOrder'] if not obj.assets_file.objects[p['m_PathID']].read_typetree().get('ID','').startswith('fiveATFireView')]
   d['portReferenceConnections']=[p for p in d['portReferenceConnections'] if not p['portReferenceId'].startswith('fiveATFireView')]
   d['portReferenceConnectionsJson']=json.dumps([p for p in json.loads(d['portReferenceConnectionsJson']) if not p['portReferenceId'].startswith('fiveATFireView')])
  rows[(name,d.get('ID','connections'))].add(digest(norm(d,obj)))
 return rows
def control_positions(env):
 rows=collections.defaultdict(set)
 for obj in env.objects:
  if obj.type.name!='Transform':continue
  name=obj.read().m_GameObject.read().m_Name
  if not name.startswith('Control '):continue
  d=obj.read_typetree();rows[name].add(digest({k:d[k] for k in ('m_LocalPosition','m_LocalRotation','m_LocalScale')}))
 return rows
old=UnityPy.load(str(BASE/'ccl_bundle'));new=UnityPy.load(str(PACK/'ccl_bundle'))
a,b=inventory(old,'Mesh'),inventory(new,'Mesh')
check(all(b.get(k)==v for k,v in a.items()),'Every existing mesh, UV, normal and tangent dataset preserved')
check(set(b)-set(a)=={'fire_window_ring','fire_window_flame','fire_window_glass'},'Only three sealed-window mesh assets added; warning reuses its lens mesh')
check(inventory(old,'Texture2D')==inventory(new,'Texture2D'),'All exterior/cab texture bytes and import colour-space flags preserved')
check(definitions(old)==definitions(new),'All existing simulation definitions/order/connections preserved after excluding six read-only fire-view nodes')
anim=lambda e:{o.read().m_Name:digest(o.read_typetree()) for o in e.objects if o.type.name=='AnimationClip'}
check(anim(old)==anim(new),'Every valve-gear/reverser/door/window animation clip preserved')
check(control_positions(old)==control_positions(new),'Every physical control retains its 0.2.3 position, rotation and scale')
def pointed(obj,p):
 assert p['m_FileID']==0 and p['m_PathID']
 return obj.assets_file.objects[p['m_PathID']]
def components(env,class_name,go_name):
 result=[]
 for o in env.objects:
  if o.type.name!='MonoBehaviour':continue
  d=o.read_typetree()
  if not d['m_GameObject']['m_PathID']:continue
  if pointed(o,d['m_Script']).read_typetree()['m_ClassName']==class_name and pointed(o,d['m_GameObject']).read_typetree()['m_Name']==go_name:result.append(o)
 return result
warning_readers=components(new,'IndicatorPortReaderProxy','Red lens')
warning_models=components(new,'IndicatorModelChangerProxy','Red lens')
check(len(warning_readers)==len(warning_models)==2,'Both engine variants export a native warning reader/model switch')
for o in warning_readers:
 d=o.read_typetree()
 check(d['portId']=='fiveATFuelCutState.OUT' and d['fuseId']=='fiveATFuse.MAIN' and d['valueMultiplier']==1 and d['valueOffset']==0,'Exported warning reads inverse tender master with native MAIN fuse gating')
for o in warning_models:
 d=o.read_typetree();models=[pointed(o,p) for p in d['indicatorModels']]
 check(d['minValue']==0 and d['maxValue']==1 and d['switchPercentage']==[.5] and [m.read_typetree()['m_Name'] for m in models]==['Unlit state','Illuminated lens'],'Exported native warning switch targets the intended off/lit models')
 check(all(not m.read_typetree()['m_IsActive'] for m in models),'Exported warning models start hidden')
 lit=models[1];lens=o.read_typetree()['m_GameObject']['m_PathID'];lit_components=[pointed(lit,p['component']) for p in lit.read_typetree()['m_Component']]
 renderer=next(x for x in lit_components if x.type.name=='MeshRenderer');mat=pointed(renderer,renderer.read_typetree()['m_Materials'][0]);md=mat.read_typetree();emission=dict(md['m_SavedProperties']['m_Colors'])['_EmissionColor']
 check(md['m_Name']=='fuel_cut_lens_lit' and emission['r']==3 and abs(emission['g']-.045)<1e-6 and abs(emission['b']-.018)<1e-6,'Exported lit warning lens has static HDR red emission')
check(not components(new,'IndicatorEmissionProxy','Red lens'),'No runtime emission writer remains on the warning lens')
fire_readers=components(new,'IndicatorPortReaderProxy','Flame behind sealed glass');fire_indicators=components(new,'IndicatorEmissionProxy','Flame behind sealed glass')
check(len(fire_readers)==len(fire_indicators)==2,'Both variants export live native fire-view indicators')
for o in fire_readers:
 d=o.read_typetree();check(d['portId']=='fiveATFireViewSignal.MUL_OUT' and d['fuseId']=='','Fire-view reader uses the read-only combustion signal without an electrical fuse')
for o in fire_indicators:
 d=o.read_typetree();r=pointed(o,d['renderers'][0]);mat=pointed(r,r.read_typetree()['m_Materials'][0])
 check(d['minValue']==0 and d['maxValue']==1 and not d['binary'] and d['lag']==0 and mat.read_typetree()['m_Name']=='fire_window_combustion','Native fire-view emission is continuous and targets the animated flame material')
windows=[o for o in new.objects if o.type.name=='Transform' and o.read().m_GameObject.read().m_Name=='Sealed fire viewing window']
check(len(windows)==4,'Both cab prefabs and their interior LOD copies contain the sealed window')
for o in windows:
 p=o.read_typetree()['m_LocalPosition'];check(abs(p['x'])<1e-6 and abs(p['y']-1.94)<1e-6 and abs(p['z']+2.83)<1e-6,'Released fire window is central and below the unchanged arm-height controls')
fire_ids=collections.Counter(o.read_typetree()['ID'] for o in new.objects if o.type.name=='MonoBehaviour' and o.read_typetree().get('ID','').startswith('fiveATFireView'))
expected={'fiveATFireViewConstants','fiveATFireViewTemperature','fiveATFireViewMinimum','fiveATFireViewPositive','fiveATFireViewGlow','fiveATFireViewSignal'}
check(set(fire_ids)==expected and set(fire_ids.values())=={2},'Each engine exports exactly six read-only fire-view signal nodes')
for folder,row in json.loads((ROOT/'reference/cp46_before_fire_window_fuel_cut/untouched_packages.json').read_text(encoding='utf-8-sig')).items():
 p=Path(folder);files={str(f.relative_to(p)):sha(f) for f in sorted(p.rglob('*')) if f.is_file()}
 check(p.exists()==row['exists'] and files==row['files'],'Separate skin/helper package unchanged: '+folder)
for source,target in [(ROOT/'unity_src/Editor',ROOT/'PROTO 5AT/Assets/5AT/Editor'),(ROOT/'unity_src/Shaders',ROOT/'PROTO 5AT/Assets/5AT/Shaders')]:
 for p in source.iterdir():
  if p.suffix in ('.cs','.shader'):check(sha(p)==sha(target/p.name),'Canonical/project source synchronized: '+p.name)
info=json.loads((PACK/'Info.json').read_text(encoding='utf-8-sig'))
check(info['Version']=='0.2.4' and info['Id']=='PROTO5AT' and info['Requirements']==['DVCustomCarLoader'],'Stable asset-only CCL pack identity and version 0.2.4')
counts={}
for name,pattern,key in [('validation.txt',r'TOTAL (\d+) checks; 0 failures','build'),('catalogue-checks.txt',r'Checks: (\d+); exit code: 0','catalogue'),('base-livery-checks.txt',r'Checks: (\d+); exit code: 0','nativeLiveries')]:
 t=(OUT/name).read_text();m=re.search(pattern,t);check(bool(m) and '\nFAIL ' not in t,'Passing '+key+' gate');counts[key]=int(m[1])
native=ROOT/'renders/cp46_fire_fuel_patch_final_v2/checks.txt';t=native.read_text();m=re.search(r'Checks: (\d+); exit code: 0',t)
check(bool(m) and '\nFAIL ' not in t,'Passing fire/fuel native mapping, broadcast, fuse and rendering gate');counts['fireFuel']=int(m[1])
(OUT/'fire-fuel-checks.txt').write_text(t)
regression=ROOT/'build_out/cp46_fuel_regression/checks.txt';t=regression.read_text();m=re.search(r'Checks: (\d+); exit code: 0',t)
check(bool(m) and '\nFAIL ' not in t,'Passing existing cab/fuel regression gate');counts['cabFuelRegression']=int(m[1])
(OUT/'cab-fuel-regression-checks.txt').write_text(t)
names=['ccl_bundle','ccl_bundle.manifest','Info.json','Wardale 5AT','Wardale 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']
check(sorted(p.name for p in PACK.iterdir())==sorted(names),'Exactly nine main pack files')
result=dict(version='0.2.4',bundleSha256=sha(PACK/'ccl_bundle'),baselineBundleSha256=sha(BASE/'ccl_bundle'),failures=0,checks=checks,exportSourceChecks=len(checks),controlsMoved=False,existingTexturesChanged=False,heatChanged=False,truckMotionChanged=False,fuelCutRootCause='Not reproduced outside the game; display changed to native model switching and reader MAIN gating',inGameAcceptance='Restored window placement and originally reported dark fuel-cut symptom need next-drive acceptance',**counts)
(OUT/'release-validation.json').write_text(json.dumps(result,indent=2))
(OUT/'review_identity.json').write_text(json.dumps(dict(version='0.2.4',bundle=str(PACK/'ccl_bundle'),sha256=result['bundleSha256']),indent=2))
(OUT/'release_manifest.json').write_text(json.dumps(dict(version='0.2.4',files=[dict(name=n,sha256=sha(PACK/n)) for n in names]),indent=2))
print(f'PASS {len(checks)} export/source checks; {counts}; bundle {result["bundleSha256"]}')
