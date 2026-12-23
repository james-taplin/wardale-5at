"""Review-only original game shader extraction. Never placed in mod payload."""
import sys,copy,json,hashlib
from pathlib import Path
R=Path(r'B:\GitHub repo\ccl_5AT');P=R/'reference/cp100_geometry_ao';sys.path.insert(0,str(R/'tools/asset_reader'));import UnityPy
e=UnityPy.load(str(P/'support/ao100_support'));O={o.path_id:o for o in e.objects};template=next(o for o in e.objects if o.type.name=='Shader');ab=next(o for o in e.objects if o.type.name=='AssetBundle');bt=ab.read_typetree();container=copy.deepcopy(bt['m_Container'][0][1]);added=[];records=[]
source=UnityPy.load(r'B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\resources.assets');sO={o.path_id:o for o in source.objects};names={'Standard','Hidden/WetSurfaceModifier','Hidden/StereoBlit','Hidden/WS_BlurNormals'}
for s in source.objects:
 if s.type.name!='Shader':continue
 t=s.read_typetree();name=t['m_ParsedForm']['m_Name']
 if name not in names:continue
 if t['m_NonModifiableTextures']:raise ValueError('Review shader requires explicit texture mapping '+name)
 for dep in t['m_Dependencies']:
  if not dep['m_FileID']:raise ValueError('Review shader has unmapped local dependency '+name)
  path=s.assets_file.externals[dep['m_FileID']-1].path
  dep['m_FileID']=next(j+1 for j,v in enumerate(template.assets_file.externals) if v.path==path)
 pid=int.from_bytes(hashlib.sha256(('5AT/AO100/native-review/'+name).encode()).digest()[:8],'little',signed=True);assert pid not in O
 obj=copy.copy(template);obj.path_id=pid;obj.data=None;obj.save_typetree(t);obj.assets_file.objects[pid]=obj;added.append(pid)
 cc=copy.deepcopy(container);cc['asset']=dict(m_FileID=0,m_PathID=pid);bt['m_Container'].append(('assets/ao100/native/'+name.replace('/','_')+'.shader',cc));records.append(dict(name=name,id=pid,source_id=s.path_id,source_shader_sha256=hashlib.sha256(s.get_raw_data()).hexdigest()))
assert {r['name'] for r in records}==names
bt['m_PreloadTable'].extend(dict(m_FileID=0,m_PathID=i) for i in added)
for k,c in bt['m_Container']:c['preloadIndex']=0;c['preloadSize']=len(bt['m_PreloadTable'])
ab.save_typetree(bt);file=P/'support/ao100_native_review_only';file.write_bytes(next(iter(e.files.values())).save(packer=(67,65)))
materials=[]
for obj in source.objects:
 if obj.type.name!='Material':continue
 t=obj.read_typetree()
 if any(k in t['m_Name'].lower() for k in ['de2','621']):materials.append(dict(name=t['m_Name'],shader=t['m_Shader'],id=obj.path_id))
(P/'native-review-shaders.json').write_text(json.dumps(dict(file=str(file),sha256=hashlib.sha256(file.read_bytes()).hexdigest(),shaders=records,DE2_named_materials_in_resources=materials,scope='Original game shader GPU review only. No redistribution or final mod dependency.'),indent=2));print(records);print('DE2 materials',materials)
