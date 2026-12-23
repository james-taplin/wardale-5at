"""Compare the combined model/repaint patch with the sealed installed 0.2.9."""
from pathlib import Path
import collections,hashlib,json,re,sys,shutil
R=Path(__file__).resolve().parents[1];ROOT=R;O=R/'build_out/release0210_model_panel_paint_final';P=O/'Wardale 5AT';B=R/'reference/cp52_before_panel_paint/installed029'
sys.path.insert(0,str(R/'tools/asset_reader'));import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
digest=lambda v:hashlib.sha256(json.dumps(v,sort_keys=True,default=lambda b:bytes(b).hex()).encode()).hexdigest()
checks=[]
def check(ok,label):
 checks.append(dict(passed=bool(ok),check=label))
 if not ok:raise AssertionError(label)
helpers=(R/'tools/audit_release027.py').read_text().split('from UnityPy.helpers.MeshHelper')[0];exec(helpers[helpers.index('def norm('):])
rawnorm=norm
def meshname(n):return re.sub(r'_model_polish$','',n)
def norm(v,obj):
 d=rawnorm(v,obj)
 if isinstance(d,dict) and d.get('type')=='Mesh':d['name']=meshname(d['name'])
 if isinstance(d,dict) and d.get('type')=='Material' and d.get('name','').endswith('_DVRT'):d['name']=d['name'][:-5]
 return d
def components(env,cls,ignore=()):
 rows=collections.defaultdict(set)
 for o in env.objects:
  if o.type.name!='MonoBehaviour':continue
  b=o.read()
  if b.m_Script.read().m_ClassName!=cls:continue
  d=o.read_typetree();name=b.m_GameObject.read().m_Name if b.m_GameObject.path_id else d.get('id',d.get('m_Name',''))
  rows[name].add(digest(norm({k:v for k,v in d.items() if k not in ignore},o)))
 return dict(rows)
old=UnityPy.load(str(B/'ccl_bundle'));new=UnityPy.load(str(P/'ccl_bundle'))
for kind in ('Texture2D','AnimationClip'):check(inventory(old,kind)==inventory(new,kind),'Every '+kind+' dataset matches installed 0.2.9')
check(definitions(old)==definitions(new),'Every native simulation definition, connection, execution order and JSON is unchanged')
def materials(env):
 result=collections.defaultdict(set)
 for o in env.objects:
  if o.type.name!='Material':continue
  d=o.read_typetree();name=d['m_Name'];name=name[:-5] if name.endswith('_DVRT') else name;d['m_Name']=name
  result[name].add(digest(norm(d,o)))
 return dict(result)
check(materials(old)==materials(new),'All finish/cab/material properties retained, allowing only canonical black-substitute name correction')
classes={o.read().m_Script.read().m_ClassName for o in old.objects if o.type.name=='MonoBehaviour'}
for cls in sorted(classes-{'CustomCarPack','PaintSubstitutions'}):check(components(old,cls)==components(new,cls),cls+' bindings unchanged')
check(components(old,'CustomCarPack',('Version','PaintSubstitutions'))==components(new,'CustomCarPack',('Version','PaintSubstitutions')),'Canonical pack/vehicle identities and dependencies unchanged')
before=transforms(old);after=transforms(new)
added={'Whistle backhead flange','Whistle bearing cheek -1','Whistle bearing cheek 1','Whistle fixed pivot spindle'}
check(set(after)-set(before)==added,'Exactly four static whistle mounting transforms added')
check(all(after[n]==values for n,values in before.items()),'Every existing transform/pivot is unchanged')
meshmap=lambda e:{meshname(o.read_typetree()['m_Name']):o for o in e.objects if o.type.name=='Mesh'}
a=meshmap(new);b=meshmap(old);check(set(a)==set(b),'All original mesh identities retained; existing cylinder primitive reused')
allowed={part+suffix for part in ('connecting_rod_L','connecting_rod_R','crosshead_piston_L','crosshead_piston_R','expansion_link_L','expansion_link_R','boiler') for suffix in ('','_LOD1','_LOD2')};changed=[]
for name,o in a.items():
 d=o.read_typetree();pre=b[name].read_typetree()
 if all(d.get(k)==pre.get(k) for k in ('m_VertexData','m_IndexBuffer','m_SubMeshes')):continue
 check(name in allowed,'Mesh change limited to requested model part: '+name);changed.append(name)
 x=MeshHandler(o.read());x.process();y=MeshHandler(b[name].read());y.process()
 topology=lambda rows:[{k:v for k,v in row.items() if k!='localAABB'} for row in rows]
 check(x.m_VertexCount==y.m_VertexCount and x.m_IndexBuffer==y.m_IndexBuffer and topology(d['m_SubMeshes'])==topology(pre['m_SubMeshes']),name+' vertex counts, triangles and material slots retained; bounds may follow requested lateral changes')
 for i in range(8):check(getattr(x,'m_UV'+str(i),None)==getattr(y,'m_UV'+str(i),None),name+' UV'+str(i)+' unchanged')
 if name.startswith('boiler'):check(x.m_Vertices==y.m_Vertices,name+' exact original nose/body shape retained')
 else:
  error=max(abs(p[i]-q[i]) for p,q in zip(x.m_Vertices,y.m_Vertices) for i in (1,2))
  check(error<.000002,name+' only lateral coordinates change (transform round-trip tolerance <2 micrometres; measured '+str(error)+')')
 if not name.startswith(('boiler','connecting_rod')):check(x.m_Normals==y.m_Normals,name+' original normals retained')
check(set(changed)==allowed,'Exactly 21 engine meshes change across three LODs; every tender/other mesh unchanged')
def colliders(env):
 rows=collections.defaultdict(set)
 for o in env.objects:
  if o.type.name in ('BoxCollider','MeshCollider','CapsuleCollider'):rows[o.read().m_GameObject.read().m_Name].add(digest(norm(o.read_typetree(),o)))
 return dict(rows)
check(colliders(old)==colliders(new),'All collision geometry/bindings unchanged, including movable rear-door player collider')
check((O/'fitting_uv_layout.json').read_bytes()==(R/'build_out/release029_tender_sides_paints/fitting_uv_layout.json').read_bytes(),'Published fitting atlas assignment unchanged')
themes=[o.read_typetree() for o in new.objects if o.type.name=='MonoBehaviour' and o.read().m_Script.read().m_ClassName=='PaintSubstitutions']
check({t['Paint'] for t in themes}=={'DVRT','DVRT_New'},'Exactly the two supported native paint themes retained')
for t in themes:
 check(len(t['Substitutions'])==3,t['Paint']+' covers engine, tender and unchanged cab')
 for sub in t['Substitutions']:
  original=sub['Original'];substitute=sub['Substitute'];x=next(o for o in new.objects if o.path_id==original['m_PathID']);y=next(o for o in new.objects if o.path_id==substitute['m_PathID'])
  check(x.read_typetree()['m_Name']==y.read_typetree()['m_Name'],t['Paint']+' material lookup names are canonical: '+x.read_typetree()['m_Name'])
  if t['Paint']=='DVRT':check(original==substitute,'DVRT uses the original dirty base material')
names=['ccl_bundle','ccl_bundle.manifest','Info.json','Wardale 5AT','Wardale 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','License/license.json']
check(sorted(str(p.relative_to(P)).replace('\\','/') for p in P.rglob('*') if p.is_file())==sorted(names),'Ten-file native CCL pack, no extra runtime DLL or artwork')
check(json.loads((P/'Info.json').read_text())['Version']=='0.2.10','Version 0.2.10')
check((P/'License/license.json').read_bytes()==(B/'License/license.json').read_bytes(),'Licence data unchanged')
for n in names[5:9]:check((P/n).read_bytes()==(R/n).read_bytes(),'Current source/package docs match: '+n)
receipt=json.loads((R/'build_out/release029_tender_sides_paints/installation_receipt.json').read_text(encoding='utf-8-sig'))
for n,value in receipt['installedHashes'].items():check(sha(Path(receipt['destination'])/n)==value.lower(),'Installed 0.2.9 untouched during rebuild: '+n)
for source in (R/'unity_src/Editor').glob('*.cs'):check(source.read_bytes()==(R/'PROTO 5AT/Assets/5AT/Editor'/source.name).read_bytes(),'Authoritative Editor source synced: '+source.name)
counts={}
for key,path,pattern in [('build',O/'validation.txt',r'TOTAL (\d+) checks; 0 failures'),('catalogue',O/'catalogue-checks.txt',r'Checks: (\d+); exit code: 0'),('nativeLiveries',O/'base-livery-checks.txt',r'Checks: (\d+); exit code: 0'),('career',O/'career-checks.txt',r'Checks: (\d+); exit code: 0'),('panelPaint',R/'renders/cp52_panel_paint_final_v3/checks.txt',r'Checks: (\d+); failures: 0'),('geometry',R/'renders/cp53_bearings_final_v3/checks.txt',r'Checks: (\d+); failures: 0'),('paintBaseline',R/'renders/cp52_panel_paint_baseline/checks.txt',r'Checks: (\d+); failures: 0')]:
 match=re.search(pattern,path.read_text(encoding='utf-8-sig'));check(bool(match),key+' report has no failures');counts[key]=int(match.group(1))
 if key in ('panelPaint','geometry','paintBaseline'):shutil.copy2(path,O/(key+'-checks.txt'))
 if key in ('panelPaint','geometry'):check('BundleSHA256: '+sha(P/'ccl_bundle') in path.read_text(),key+' checks refer to the exact final exported bundle')
audit=dict(version='0.2.10',previousVersion='0.2.9',failures=0,**counts,exportSourceChecks=len(checks),bundleSha256=sha(P/'ccl_bundle'),modelMeshChanged=True,tenderMeshChanged=False,whistleMountAdded=True,canonicalPaintFallback=True,nativePaints=['DVRT','DVRT_New'],existingTexturesChanged=False,controlsMoved=False,fireWindowMoved=False,physicsChanged=False,runtimeDllAdded=False,repaintCommandChanged=False,passengerTracksUsed=False,licenseArtwork=False,licensePrice=75000,consistPrice=200000,spawnRadioEntries=['Wardale 5AT','Wardale 5AT Tender'],inGameAcceptance='Exported geometry, full motion/LOD clearance and actual Skin Manager repaint fallback tested in Editor. Latest live appearance/repaint and rear-door acceptance remain for next drive.',checks=checks)
(O/'release-validation.json').write_text(json.dumps(audit,indent=2));(O/'release_manifest.json').write_text(json.dumps(dict(version='0.2.10',files=[dict(name=n,sha256=sha(P/n)) for n in names]),indent=2))
print(json.dumps({k:v for k,v in audit.items() if k!='checks'},indent=2))
