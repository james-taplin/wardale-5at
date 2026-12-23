"""Seal staged career data against installed 0.2.5, preserving runtime assets."""
from pathlib import Path
import collections,hashlib,json,re,sys
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release026_career_integration_final';PACK=OUT/'Wardale 5AT'
BASE=ROOT/'build_out/release025_single_vehicle_entries/Wardale 5AT'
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

old=UnityPy.load(str(BASE/'ccl_bundle'));new=UnityPy.load(str(PACK/'ccl_bundle'))
for kind in ('Mesh','Texture2D','AnimationClip'):check(inventory(old,kind)==inventory(new,kind),'All unique '+kind+' datasets unchanged from 0.2.5')
check(definitions(old)==definitions(new),'All native simulation definitions, JSON, order and connections preserved')
check(transforms(old)==transforms(new),'All transforms unchanged, including physical controls and sealed fire window')
for kind in ('IndicatorPortReaderProxy','IndicatorEmissionProxy','IndicatorModelChangerProxy'):
 check(components(old,kind)==components(new,kind),kind+' bindings preserved')
price_fields=('bodyPrice','wheelsPrice','mechanicalPowertrainPrice','electricalPowertrainPrice')
for cls in ('CustomCarType','CustomCarVariant'):
 before=assets(old,cls);after=assets(new,cls)
 check(set(before)==set(after)=={'PROTO5AT','PROTO5AT_tender'},cls+' retains exactly two canonical IDs')
 for id,o in after.items():
  d=norm(o.read_typetree(),o);pre=norm(before[id].read_typetree(),before[id]);tender=id.endswith('_tender')
  if cls=='CustomCarType':
   check(d['GeneralLicense']==('' if tender else 'WARDALE5AT'),id+' operating licence requirement')
   for obj in (d,pre):obj.pop('GeneralLicense')
   expected=dict(zip(price_fields,[35000,5000,0,0] if tender else [120000,20000,20000,0]))
   for key in ('damage','damageJson'):
    check({f:d[key][f] for f in price_fields}==expected,id+' '+key+' native component prices')
    for obj in (d,pre):
     for f in price_fields:obj[key].pop(f)
   check(d==pre,id+' entire type unchanged apart from licence/prices; HP/resistance unchanged')
  else:
   expected=[] if tender else [{'Track':0,'AdditionalLiveries':['PROTO5AT_tender']},{'Track':100,'AdditionalLiveries':['PROTO5AT_tender']}]
   check(d['LocoSpawnGroups']==expected,id+' only supported city locomotive groups, each with tender')
   check(d['_spawnGroupJson']==([] if tender else [{'Track':'CitySouth','AdditionalLiveries':['PROTO5AT_tender']},{'Track':'CityWest','AdditionalLiveries':['PROTO5AT_tender']}]),id+' serialized spawn groups consistent')
   for obj in (d,pre):
    for k in ('LocoSpawnGroups','_spawnGroupJson'):obj.pop(k)
   check(d==pre,id+' entire canonical variant unchanged apart from spawn groups')
pages=named_assets(new,'CatalogPage');old_pages=named_assets(old,'CatalogPage')
check(set(pages)==set(old_pages) and len(pages)==2,'Exactly two original catalogue pages')
for name,o in pages.items():
 d=norm(o.read_typetree(),o);pre=norm(old_pages[name].read_typetree(),old_pages[name])
 check(d['HidePrice']==0,name+' native unit price enabled')
 for obj in (d,pre):
  obj.pop('HidePrice');obj['TechList'].pop('Tech7')
 check(d==pre,name+' other catalogue content and diagram retained')
license=json.loads((PACK/'License/license.json').read_text(encoding='utf-8'))
check(license==json.loads((ROOT/'career/License/license.json').read_text(encoding='utf-8')),'Licence export equals canonical source')
check(license['Identifier']=='WARDALE5AT' and license['LicenseType']==0 and license['Price']==75000,'General Wardale licence costs 75,000')
check(license['InsuranceFeeQuotaIncrease']==license['BonusTimeDecreasePercentage']==0 and license['RequiredGeneralLicenseId']==license['RequiredJobLicenseId']=='','No extra licence penalties or prerequisites')
check(not (PACK/'License/icon.png').exists(),'Rejected icon omitted; no replacement artwork')
info=json.loads((PACK/'Info.json').read_text(encoding='utf-8-sig'))
check(info['Id']=='PROTO5AT' and info['Version']=='0.2.6' and info['Requirements']==['DVCustomCarLoader','DVCustomLicenses'],'Stable identity with standard CCL/Custom Licenses dependencies')
check(not info.get('AssemblyName') and not info.get('EntryMethod'),'No runtime DLL entry point')
for source,target in [(ROOT/'unity_src/Editor',ROOT/'PROTO 5AT/Assets/5AT/Editor'),(ROOT/'unity_src/Shaders',ROOT/'PROTO 5AT/Assets/5AT/Shaders')]:
 for p in source.iterdir():
  if p.suffix in ('.cs','.shader'):check(sha(p)==sha(target/p.name),'Canonical/project synchronized: '+p.name)
# Detect concurrent-session changes, preserving the strict main installation baseline.
snapshot=json.loads((ROOT/'reference/cp48_before_career_integration/packages_before_build.json').read_text())
package_changes=[]
for folder,row in snapshot.items():
 p=Path(folder);actual={str(f.relative_to(p)):sha(f) for f in p.rglob('*') if f.is_file()}
 same=p.exists()==row['exists'] and actual==row['files']
 if p.name=='PROTO 5AT':check(same,'Running game retains verified installed 0.2.5 pack unchanged')
 elif same:check(True,'Separate package unchanged: '+folder)
 else:package_changes.append(dict(path=folder,changedFiles=sorted(k for k in set(actual)|set(row['files']) if actual.get(k)!=row['files'].get(k))))
counts={}
for file,pattern,key in [('validation.txt',r'TOTAL (\d+) checks; 0 failures','build'),('catalogue-checks.txt',r'Checks: (\d+); exit code: 0','catalogue'),('base-livery-checks.txt',r'Checks: (\d+); exit code: 0','nativeLiveries'),('career-checks.txt',r'Checks: (\d+); exit code: 0','career')]:
 t=(OUT/file).read_text(encoding='utf-8');m=re.search(pattern,t);check(bool(m) and '\nFAIL ' not in t,'Passing '+key+' gate');counts[key]=int(m[1])
native=ROOT/'build_out/cp48_career_native_no_icon/checks.txt'
t=native.read_text(encoding='utf-8');m=re.search(r'Checks: (\d+); exit code: 0',t)
check(bool(m) and '\nFAIL ' not in t,'Actual native licence and installed ownership pricing pass');counts['careerNative']=int(m[1]);(OUT/'career-native-checks.txt').write_text(t,encoding='utf-8')
names=['ccl_bundle','ccl_bundle.manifest','Info.json','Wardale 5AT','Wardale 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','License/license.json']
check(sorted(p.relative_to(PACK).as_posix() for p in PACK.rglob('*') if p.is_file())==sorted(names),'Exactly ten pack files, licence JSON only, no DLL or artwork')
for name in ['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:check(sha(ROOT/name)==sha(PACK/name),'Current source/pack document synchronized: '+name)
result=dict(version='0.2.6',deploymentState='staged; installed 0.2.5 unchanged',bundleSha256=sha(PACK/'ccl_bundle'),baselineBundleSha256=sha(BASE/'ccl_bundle'),failures=0,exportSourceChecks=len(checks),checks=checks,licensePrice=75000,enginePrice=160000,tenderPrice=40000,consistPrice=200000,pricesMode='catalogue',priceFieldsAlsoGovernRepairs=True,careerSpawners=['LocoSpawnerCS','LocoSpawnerCW1'],passengerTracksUsed=False,spawnRadioEntries=['Wardale 5AT','Wardale 5AT Tender'],catalogueRegistrations=2,runtimeDllAdded=False,licenseArtwork=False,physicsChanged=False,controlsMoved=False,existingTexturesChanged=False,repaintCommandChanged=False,installedLocoOwnershipVersion='1.6.1',upstreamLocoOwnershipVersion='1.7.0',concurrentPackageChanges=package_changes,inGameAcceptance='Fresh-launch licence screen/purchase, both city spawn pools, coupled-set ownership transaction, catalogue booklet prices/two entries, passenger coach/jobs, repaint and save/load still need testing',**counts)
(OUT/'release-validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
(OUT/'review_identity.json').write_text(json.dumps(dict(version='0.2.6',deploymentState='staged',bundle=str(PACK/'ccl_bundle'),sha256=result['bundleSha256']),indent=2),encoding='utf-8')
(OUT/'release_manifest.json').write_text(json.dumps(dict(version='0.2.6',deploymentState='staged',files=[dict(name=n,sha256=sha(PACK/n)) for n in names]),indent=2),encoding='utf-8')
print(f'PASS {len(checks)} export/source checks; {counts}; bundle {result["bundleSha256"]}; separate concurrent changes {len(package_changes)}. Not installed.')
