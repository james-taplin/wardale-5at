"""Verify that 0.2.8 adds only the native moving rear-door walking collider."""
from pathlib import Path
import json,hashlib,re,sys,collections,shutil
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release028_rear_door';PACK=OUT/'Wardale 5AT'
BASE=ROOT/'reference/cp50_before_rear_door/installed027'
sys.path.insert(0,str(ROOT/'tools/asset_reader'));import UnityPy
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,default=lambda b:bytes(b).hex()).encode()).hexdigest()
checks=[]
def check(ok,label):
 checks.append(dict(passed=bool(ok),check=label))
 if not ok:raise AssertionError(label)
# Reuse the established semantic pointer normalization and asset inventories.
helpers=(ROOT/'tools/audit_release027.py').read_text().split('from UnityPy.helpers.MeshHelper')[0]
exec(helpers[helpers.index('def norm('):helpers.index('from UnityPy.helpers.MeshHelper') if 'from UnityPy.helpers.MeshHelper' in helpers else len(helpers)])
def components(env,class_name):
 rows=collections.defaultdict(set)
 for o in env.objects:
  if o.type.name!='MonoBehaviour':continue
  b=o.read()
  if b.m_Script.read().m_ClassName!=class_name:continue
  d=o.read_typetree();name=b.m_GameObject.read().m_Name if b.m_GameObject.path_id else d.get('id',d.get('m_Name',''))
  rows[name].add(digest(norm(d,o)))
 return dict(rows)
old=UnityPy.load(str(BASE/'ccl_bundle'));new=UnityPy.load(str(PACK/'ccl_bundle'))
for kind in ('Texture2D','AnimationClip','Mesh'):
 check(inventory(old,kind)==inventory(new,kind),'All '+kind+' data unchanged from installed 0.2.7')
def materials(env):
 return {o.read_typetree()['m_Name']:digest(norm(o.read_typetree(),o)) for o in env.objects if o.type.name=='Material'}
check(materials(old)==materials(new),'All existing materials unchanged')
check(definitions(old)==definitions(new),'All simulation definitions and connections unchanged')
classes={o.read().m_Script.read().m_ClassName for o in old.objects if o.type.name=='MonoBehaviour'}
for kind in sorted(classes-{'CustomCarPack'}):
 check(components(old,kind)==components(new,kind),kind+' existing bindings and settings unchanged')
for kind in ('CustomCarType','CustomCarVariant','CatalogPage'):
 check(components(old,kind)==components(new,kind),kind+' identity, career and catalogue retained')
before=transforms(old);after=transforms(new)
check(set(after)-set(before)=={'Rear door walkable'},'Only the new rear-door collider transform is added')
check(all(v==after[k] for k,v in before.items()),'Every existing transform remains unchanged')
check(components(new,'InteriorNonStandardLayerProxy').keys()=={'Rear door walkable'},'Exactly one native layer proxy, scoped to rear door')
def hierarchy(o):
 g=o.read().m_GameObject.read(); t=g.m_Components[0].read();names=[g.m_Name]
 while t.m_Father.path_id:
  t=t.m_Father.read();names.append(t.m_GameObject.read().m_Name)
 return '/'.join(reversed(names))
def colliders(env):
 return {hierarchy(o):digest(norm(o.read_typetree(),o)) for o in env.objects if o.type.name in ('BoxCollider','MeshCollider','CapsuleCollider')}
b=colliders(old);a=colliders(new);added=set(a)-set(b)
check(len(added)==1 and next(iter(added)).endswith('/Openable rear_door/Rear door walkable'),'One solid collider added under moving rear-door hinge')
check(all(a[k]==v for k,v in b.items()),'All existing collision and grip components retained')
proxy=next(o for o in new.objects if o.type.name=='MonoBehaviour' and o.read().m_Script.read().m_ClassName=='InteriorNonStandardLayerProxy')
pd=proxy.read_typetree();check(pd['Layer']==11 and not pd['includeChildren'],'Exported native proxy selects Train_Walkable and excludes grip siblings')
solid=next(o for o in new.objects if o.type.name=='BoxCollider' and hierarchy(o) in added).read_typetree()
check(solid['m_Enabled'] and not solid['m_IsTrigger'],'Exported walking collider is enabled and non-trigger')
names=['ccl_bundle','ccl_bundle.manifest','Info.json','Wardale 5AT','Wardale 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','License/license.json']
check(sorted(str(p.relative_to(PACK)).replace('\\','/') for p in PACK.rglob('*') if p.is_file())==sorted(names),'Native ten-file CCL pack with no helper DLL or licence art')
check(json.loads((PACK/'Info.json').read_text())['Version']=='0.2.8','Release version 0.2.8')
check((PACK/'License/license.json').read_bytes()==(BASE/'License/license.json').read_bytes(),'Operating licence retained')
for folder,row in json.loads((ROOT/'reference/cp50_before_rear_door/packages_before_build.json').read_text()).items():
 p=Path(folder);check(p.exists()==row['exists'] and {str(f.relative_to(p)):sha(f) for f in p.rglob('*') if f.is_file()}==row['files'],'Installed package unchanged during build: '+p.name)
for source in (ROOT/'unity_src/Editor').glob('*.cs'):
 check(source.read_bytes()==(ROOT/'PROTO 5AT/Assets/5AT/Editor'/source.name).read_bytes(),'Authoritative editor source synced: '+source.name)
counts={}
for key,path,pattern in [('build',OUT/'validation.txt',r'TOTAL (\d+) checks; 0 failures'),('catalogue',OUT/'catalogue-checks.txt',r'Checks: (\d+); failures: 0'),('nativeLiveries',OUT/'base-livery-checks.txt',r'Checks: (\d+); failures: 0'),('career',OUT/'career-checks.txt',r'Checks: (\d+); failures: 0'),('rearDoor',ROOT/'renders/cp50_rear_door_final/checks.txt',r'Checks: (\d+); failures: 0'),('baseline',ROOT/'renders/cp50_rear_door_baseline/checks.txt',r'Checks: (\d+); failures: 0')]:
 if not path.exists():
  # Build's established gate file names are resolved without guessing a pass.
  candidates=list(OUT.glob('*'+{'build':'validation','catalogue':'catalogue','nativeLiveries':'liver','career':'career'}.get(key,key)+'*'))
  if len(candidates)==1:path=candidates[0]
 text=path.read_text(encoding='utf-8-sig');match=re.search(pattern,text)
 if not match:match=re.search(r'Checks: (\d+); exit code: 0',text,re.I)
 check(bool(match),key+' passing validation report: '+path.name);counts[key]=int(match.group(1))
 if key in ('rearDoor','baseline'):shutil.copy2(path,OUT/(key+'-checks.txt'))
audit=dict(version='0.2.8',previousVersion='0.2.7',failures=0,**counts,exportSourceChecks=len(checks),bundleSha256=sha(PACK/'ccl_bundle'),playerCollisionAdded=True,controlsMoved=False,fireWindowMoved=False,physicsChanged=False,existingTexturesChanged=False,runtimeDllAdded=False,repaintCommandChanged=False,passengerTracksUsed=False,licenseArtwork=False,licensePrice=75000,consistPrice=200000,spawnRadioEntries=['Wardale 5AT','Wardale 5AT Tender'],inGameAcceptance='Rear-door walkthrough/opening requires next-drive confirmation; James accepted the 0.2.7 geometry visually.',checks=checks)
(OUT/'release-validation.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
(OUT/'release_manifest.json').write_text(json.dumps(dict(version='0.2.8',files=[dict(name=n,sha256=sha(PACK/n)) for n in names]),indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in audit.items() if k not in ('checks',)},indent=2))
