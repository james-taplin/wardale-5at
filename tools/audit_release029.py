"""Seal the tender-only mesh and native base-paint correction against installed 0.2.8."""
from pathlib import Path
import json,hashlib,re,sys,collections,shutil,math
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'build_out/release029_tender_sides_paints';PACK=OUT/'Wardale 5AT';BASE=ROOT/'reference/cp51_before_tender_sides/installed028'
sys.path.insert(0,str(ROOT/'tools/asset_reader'));import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
digest=lambda v:hashlib.sha256(json.dumps(v,sort_keys=True,default=lambda b:bytes(b).hex()).encode()).hexdigest()
checks=[]
def check(ok,label):
 checks.append(dict(passed=bool(ok),check=label))
 if not ok:raise AssertionError(label)
helpers=(ROOT/'tools/audit_release027.py').read_text().split('from UnityPy.helpers.MeshHelper')[0];exec(helpers[helpers.index('def norm('):])
original_norm=norm
def norm(v,obj):
 result=original_norm(v,obj)
 if isinstance(result,dict) and result.get('type')=='Mesh' and isinstance(result.get('name'),str):result['name']=re.sub(r'_tender_sides$','',result['name'])
 return result
def components(env,class_name,ignore=()):
 rows=collections.defaultdict(set)
 for o in env.objects:
  if o.type.name!='MonoBehaviour':continue
  b=o.read()
  if b.m_Script.read().m_ClassName!=class_name:continue
  d=o.read_typetree();name=b.m_GameObject.read().m_Name if b.m_GameObject.path_id else d.get('id',d.get('m_Name',''))
  d={k:v for k,v in d.items() if k not in ignore};rows[name].add(digest(norm(d,o)))
 return dict(rows)
old=UnityPy.load(str(BASE/'ccl_bundle'));new=UnityPy.load(str(PACK/'ccl_bundle'))
for kind in ('Texture2D','AnimationClip'):check(inventory(old,kind)==inventory(new,kind),'All '+kind+' data unchanged from installed 0.2.8')
def materials(env):return {o.read_typetree()['m_Name']:digest(norm(o.read_typetree(),o)) for o in env.objects if o.type.name=='Material'}
check(materials(old)==materials(new),'All blue/black/cab and other material properties remain unchanged')
check(definitions(old)==definitions(new),'All native simulation definitions, JSON, order and connections unchanged')
classes={o.read().m_Script.read().m_ClassName for o in old.objects if o.type.name=='MonoBehaviour'}
for cls in sorted(classes-{'CustomCarPack','PaintSubstitutions','TrainCarPaintProxy'}):check(components(old,cls)==components(new,cls),cls+' existing control/career/collision bindings retained')
check(components(old,'CustomCarPack',('Version','PaintSubstitutions'))==components(new,'CustomCarPack',('Version','PaintSubstitutions')),'Pack identity, dependencies and canonical vehicle registration unchanged')
check(components(old,'TrainCarPaintProxy',('CurrentTheme',))==components(new,'TrainCarPaintProxy',('CurrentTheme',)),'Only initial native paint-theme ID changes in paint proxies')
check(transforms(old)==transforms(new),'All existing transforms and pivots unchanged')
meshmap=lambda env:{re.sub(r'_tender_sides$','',o.read_typetree()['m_Name']):o for o in env.objects if o.type.name=='Mesh'}
def world_vertices(mesh,vertices):
 # Imported FBX vertices retain their authoring basis; use the exported
 # prefab transform chain, just as the Unity geometry measurements do.
 mf=next(o.read() for o in mesh.assets_file.objects.values() if o.type.name=='MeshFilter' and o.read().m_Mesh.path_id==mesh.path_id)
 t=mf.m_GameObject.read().m_Components[0].read();chain=[]
 while True:
  chain.append(t)
  if not t.m_Father.path_id:break
  t=t.m_Father.read()
 def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
 result=[]
 for point in vertices:
  p=tuple(point)
  for t in chain:
   s=t.m_LocalScale;r=t.m_LocalRotation;loc=t.m_LocalPosition;p=(p[0]*s.x,p[1]*s.y,p[2]*s.z)
   q=(r.x,r.y,r.z);uv=cross(q,p);uuv=cross(q,uv);p=tuple(p[i]+2*(r.w*uv[i]+uuv[i])+getattr(loc,'xyz'[i]) for i in range(3))
  result.append(p)
 return result
b=meshmap(old);a=meshmap(new);check(set(b)==set(a),'All original mesh parts retained after derived-mesh naming')
allowed={'tender_body_clear_link','tender_body_LOD1_clear_link','tender_body_LOD2_clear_link'};changed=[]
for name,o in a.items():
 d=o.read_typetree();pd=b[name].read_typetree()
 if all(d.get(k)==pd.get(k) for k in ('m_VertexData','m_IndexBuffer','m_SubMeshes')):continue
 changed.append(name);check(name in allowed,'Changed mesh is tender body at an existing LOD: '+name)
 before=MeshHandler(b[name].read());before.process();after=MeshHandler(o.read());after.process()
 check(before.m_Vertices==after.m_Vertices and before.m_VertexCount==after.m_VertexCount,name+' all original vertex positions/counts retained')
 for uv in range(8):check(getattr(before,'m_UV'+str(uv),None)==getattr(after,'m_UV'+str(uv),None),name+' UV'+str(uv)+' unchanged')
 bt=before.get_triangles();at=after.get_triangles();v=world_vertices(b[name],before.m_Vertices)
 def bead(t):return any(all(1.2988<=abs(v[i][0])<=1.3062 and abs(v[i][1]-y)<.0082 for i in t) for y in (2.038,2.223,2.532))
 expected=[[t for t in sub if not bead(t)] for sub in bt]
 if at!=expected:print(name,'triangle counts old/expected/new:',[len(s) for s in bt],[len(s) for s in expected],[len(s) for s in at])
 check(at==expected,name+' only the six decorative bead boxes lose triangles, preserving gold lining and water submesh')
 check(sum(len(t) for t in bt)-sum(len(t) for t in at)==72,name+' removes exactly 72 unwanted bead triangles')
 flat=set()
 for sub in bt:
  for t in sub:
   p=[v[i] for i in t]
   if not all(abs(abs(q[0])-1.3)<.00002 and q[0]*p[0][0]>0 for q in p):continue
   x=tuple(p[1][i]-p[0][i] for i in range(3));y=tuple(p[2][i]-p[0][i] for i in range(3));cross=(x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0]);mag=math.sqrt(sum(c*c for c in cross))
   if mag>1e-6 and abs(cross[0])/mag>.99999:flat.update(t)
 normal_changes={i for i,(pre,post) in enumerate(zip(before.m_Normals,after.m_Normals)) if pre!=post}
 check(normal_changes and normal_changes<=flat,name+' normals change only on vertices belonging to physically flat side faces')
 check(all(abs(after.m_Normals[i][0])>.99999 and abs(after.m_Normals[i][1])<.00002 and abs(after.m_Normals[i][2])<.00002 for i in flat),name+' flat-panel normals are uniformly perpendicular')
 tangent_changes={i for i,(pre,post) in enumerate(zip(before.m_Tangents,after.m_Tangents)) if pre!=post}
 check(tangent_changes<=flat,name+' tangent changes stay within corrected flat-panel vertices')
 check(all(before.m_Tangents[i][3]==after.m_Tangents[i][3] for i in range(before.m_VertexCount)),name+' tangent handedness retained')
check(set(changed)==allowed,'Exactly three tender body meshes change; engine and all other meshes retained')
def colliders(env):
 rows=collections.defaultdict(set)
 for o in env.objects:
  if o.type.name not in ('BoxCollider','MeshCollider','CapsuleCollider'):continue
  rows[o.read().m_GameObject.read().m_Name].add(digest(norm(o.read_typetree(),o)))
 return dict(rows)
check(colliders(old)==colliders(new),'Collider geometry/bindings retained, including moving rear-door player collider; tender walkable uses corrected same-identity body mesh')
themes=[o for o in new.objects if o.type.name=='MonoBehaviour' and o.read().m_Script.read().m_ClassName=='PaintSubstitutions']
check({o.read_typetree()['Paint'] for o in themes}=={'DVRT','DVRT_New'},'Exactly two native paint definitions, correct standard DV IDs')
for o in themes:
 d=o.read_typetree();check(len(d['Substitutions'])==3,d['Paint']+' covers engine, tender and protected cab')
for o in new.objects:
 if o.type.name=='MonoBehaviour' and o.read().m_Script.read().m_ClassName=='TrainCarPaintProxy':check(o.read_typetree()['CurrentTheme']=='DVRT_New','Native initial theme is clean blue: '+o.read().m_GameObject.read().m_Name)
names=['ccl_bundle','ccl_bundle.manifest','Info.json','Wardale 5AT','Wardale 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','License/license.json']
check(sorted(str(p.relative_to(PACK)).replace('\\','/') for p in PACK.rglob('*') if p.is_file())==sorted(names),'Ten-file native CCL pack; no runtime DLL, extra required skin pack or licence icon')
check(json.loads((PACK/'Info.json').read_text())['Version']=='0.2.9','Release version 0.2.9')
check((PACK/'License/license.json').read_bytes()==(BASE/'License/license.json').read_bytes(),'Operating licence unchanged')
for name in names[5:9]:check((PACK/name).read_bytes()==(ROOT/name).read_bytes(),'Current source/package documentation matches: '+name)
for folder,row in json.loads((ROOT/'reference/cp51_before_tender_sides/packages_before_build.json').read_text()).items():
 p=Path(folder)
 if p.name!='PROTO 5AT':continue # Other sessions may legitimately deploy their own skins; installer snapshots their current state.
 check(p.exists()==row['exists'] and {str(f.relative_to(p)):sha(f) for f in p.rglob('*') if f.is_file()}==row['files'],'Installed 0.2.8 remained unchanged during the build')
for source in (ROOT/'unity_src/Editor').glob('*.cs'):check(source.read_bytes()==(ROOT/'PROTO 5AT/Assets/5AT/Editor'/source.name).read_bytes(),'Authoritative editor source synced: '+source.name)
counts={}
for key,path,pattern in [('build',OUT/'validation.txt',r'TOTAL (\d+) checks; 0 failures'),('catalogue',OUT/'catalogue-checks.txt',r'Checks: (\d+); exit code: 0'),('nativeLiveries',OUT/'base-livery-checks.txt',r'Checks: (\d+); exit code: 0'),('career',OUT/'career-checks.txt',r'Checks: (\d+); exit code: 0'),('tenderSides',ROOT/'renders/cp51_tender_sides_final/checks.txt',r'Checks: (\d+); failures: 0'),('baseline',ROOT/'renders/cp51_tender_sides_baseline/checks.txt',r'Checks: (\d+); failures: 0')]:
 match=re.search(pattern,path.read_text(encoding='utf-8-sig'));check(bool(match),key+' report has no failures');counts[key]=int(match.group(1))
 if key in ('tenderSides','baseline'):shutil.copy2(path,OUT/(key+'-checks.txt'))
audit=dict(version='0.2.9',previousVersion='0.2.8',failures=0,**counts,exportSourceChecks=len(checks),bundleSha256=sha(PACK/'ccl_bundle'),tenderMeshChanged=True,nativePaints=['DVRT_New','DVRT'],existingTexturesChanged=False,controlsMoved=False,fireWindowMoved=False,physicsChanged=False,runtimeDllAdded=False,repaintCommandChanged=False,passengerTracksUsed=False,licenseArtwork=False,licensePrice=75000,consistPrice=200000,spawnRadioEntries=['Wardale 5AT','Wardale 5AT Tender'],inGameAcceptance='Native paint lookup/material application and shaded model comparisons passed in editor; live menus, latest appearance and rear door remain for next-drive confirmation.',checks=checks)
(OUT/'release-validation.json').write_text(json.dumps(audit,indent=2));(OUT/'release_manifest.json').write_text(json.dumps(dict(version='0.2.9',files=[dict(name=n,sha256=sha(PACK/n)) for n in names]),indent=2))
print(json.dumps({k:v for k,v in audit.items() if k!='checks'},indent=2))
