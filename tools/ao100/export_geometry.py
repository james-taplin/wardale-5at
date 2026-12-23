"""Extract actual baseline geometry and classify AO receivers/occluders separately."""
from pathlib import Path
import sys,json,hashlib,collections
import numpy as np
R=Path(r'B:\GitHub repo\ccl_5AT');OUT=R/'reference/cp100_geometry_ao';sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
inv=json.loads((OUT/'material-uv-inventory.json').read_text());E=UnityPy.load(inv['bundle']);O={o.path_id:o for o in E.objects};C={};primitive_info={}
primitive_bundle=OUT/'primitives/ao100_primitives'
if primitive_bundle.exists():
 PE=UnityPy.load(str(primitive_bundle))
 for obj in PE.objects:
  if obj.type.name=='Mesh':
   name=obj.read().m_Name
   if name.startswith(('AO_source_builtin_','builtin_')):
    bid=int(name.split('_')[3] if name.startswith('AO_source_') else name.split('_')[1]);O[bid]=obj;primitive_info[bid]=dict(support_bundle=str(primitive_bundle),support_mesh_id=obj.path_id,name=name)
def t(i):
 if i not in C:C[i]=O[i].read_typetree()
 return C[i]
M={m['id']:m for m in inv['materials']};MF={t(i)['m_GameObject']['m_PathID']:i for i,o in O.items() if o.type.name=='MeshFilter'}
transforms={i:t(i) for i,o in O.items() if o.type.name=='Transform'};gotrans={v['m_GameObject']['m_PathID']:i for i,v in transforms.items()}
def inactive_ancestors(go):
 out=[];tr=gotrans[go]
 while tr:
  v=transforms[tr];g=t(v['m_GameObject']['m_PathID'])
  if not g['m_IsActive']:out.append(g['m_Name'])
  tr=v['m_Father']['m_PathID']
 return out
lods={}
for i,o in O.items():
 if o.type.name=='LODGroup':
  for li,l in enumerate(t(i)['m_LODs']):
   for p in l.get('renderers',l.get('m_Renderers',[])):
    lods.setdefault(p.get('renderer',p)['m_PathID'],set()).add(li)
dest=OUT/'geometry';dest.mkdir(exist_ok=True);rows=[];ex=[];meshes={}
for r in inv['renderers']:
 p=r['path'];root=p.split('/')[0];mid=r['mesh_id'];rr=dict(r);rr['mesh_filter_id']=MF[r['go']]
 if root not in ['PROTO5AT_template','PROTO5AT_tender_template','PROTO5AT_interior','PROTO5AT_interactables','PROTO5AT_tender_interactables']:continue
 inactive=inactive_ancestors(r['go']);rr['inactive_ancestors']=inactive
 if inactive:rr['reason']='inactive_normal_prefab_branch';ex.append(rr);continue
 # The fallback cab contains the same controls; actual interior is supplied
 # separately. Do not superpose it in either the near environment or receivers.
 if '/[interior LOD]/' in p:rr['reason']='fallback_cab_duplicate';ex.append(rr);continue
 if any(k in p for k in ['[car plate anchor','[coupler_rig','5AT lighting','5AT intact glass']):rr['reason']='native_preview_light_or_coupler';ex.append(rr);continue
 membership=sorted(lods.get(r['renderer_id'],set()))
 if not membership:membership=[2] if '/Visual LOD2' in p else [1] if '/Visual LOD1' in p else [0,1,2]
 level=min(membership)
 mats=[M[i] for i in r['materials']];eligible=[]
 for m in mats:
  shader=m['shader'];n=m['name'].lower()
  ok=shader in ['Standard','5AT/Dry Interior','5AT/Matte Underframe'] and m['floats'].get('_Mode',0)==0
  if n=='water' or any(k in n for k in ['label','lens','glass','light','glow','dial','scale','water_column','water_scale','infoplate','plate_text']):ok=False
  eligible.append(ok)
 vehicle='tender' if 'tender' in root else 'engine'
 domain='interior' if root=='PROTO5AT_interior' else vehicle
 mode='fixed';group=vehicle+'_fixed'
 if '/[anim] wheels/' in p or '/[anim] reverser/' in p:
  mode='rigid';group=p.split('/[anim] ')[0]+'/[anim] '+p.split('/[anim] ')[1].split('/')[0]+'/'+p.split('/[anim] ')[1].split('/')[1]
 elif '/[axle]/' in p:mode='rigid';group=p.split('/[axle]/')[0]+'/[axle]/'+p.split('/[axle]/')[1].split('/')[0]
 elif 'Native cylinder shoe carrier/' in p:mode='rigid';group=p.split('Native cylinder shoe carrier/')[0]+'Native cylinder shoe carrier'
 elif '/5AT articulated connection/' in p:mode='rigid';group=p.rsplit('/',1)[0]
 elif any(k in p.lower() for k in ['wiper rotor','indicator ','needle_','/needle/','/fuel flow gauge/spindle']):mode='rigid';group=p.rsplit('/',1)[0]
 elif root.endswith('interactables'):mode='rigid';group='/'.join(p.split('/')[:2])
 elif '/Controls/Control ' in p:mode='rigid';group=p.split('/Controls/Control ')[0]+'/Controls/Control '+p.split('/Controls/Control ')[1].split('/')[0]
 elif '/Bogie' in p:mode='rigid';group='/'.join(p.split('/')[:3])
 receiver_group=group;receiver_mode=mode
 if len(membership)>1:
  # One native renderer cannot change UV/texture with a LOD switch. Bake
  # the same always-present rigid subset only; its context is exactly the
  # same at each LOD. It can remain a fixed occluder in each body's bake.
  receiver_group=group+'/LOD_shared_stable_subset';receiver_mode='rigid'
 rr.update(lod=level,lod_levels=membership,vehicle=vehicle,domain=domain,bake_mode=mode,rigid_group=group,receiver_group=receiver_group,receiver_mode=receiver_mode,receiver=any(eligible),occluder=any(eligible),submesh_eligible=eligible)
 if mid not in O:rr['reason']='external_builtin_geometry_requires_native_export';ex.append(rr);continue
 if not any(eligible):rr['reason']='excluded_surface_shader_or_glass_label_lamp';ex.append(rr);continue
 if mid not in meshes:
  h=MeshHandler(O[mid].read());h.process();parts=[np.asarray(x,dtype=np.int64).reshape(-1,3) for x in h.get_triangles()]
  a=dict(vertices=np.asarray(h.m_Vertices,dtype=np.float32)[:,:3],normals=np.asarray(h.m_Normals,dtype=np.float32)[:,:3],triangles=np.concatenate(parts),counts=np.array([len(x) for x in parts]),uv0=np.asarray(h.m_UV0,dtype=np.float32)[:,:2] if h.m_UV0 else np.empty((0,2)),tangents=np.asarray(h.m_Tangents,dtype=np.float32))
  file=dest/(str(mid)+'.npz');np.savez_compressed(file,**a);meshes[mid]=dict(file=str(file),name=r['mesh'],raw_sha256=hashlib.sha256(O[mid].get_raw_data()).hexdigest(),primitive=primitive_info.get(mid))
 rows.append(rr)
report=dict(baseline=inv['bundle'],sha256=inv['sha256'],renderers=rows,meshes=meshes,exclusions=ex,policy='Receivers/occluders explicit. Fixed excludes all moving; rigid bakes use group only. LODs never superposed. Excluded physical primitives are unresolved, not automatically neutral.')
(OUT/'geometry-inventory.json').write_text(json.dumps(report,indent=2));print('receivers',len(rows),'meshes',len(meshes),'lods',collections.Counter((r['domain'],r['lod']) for r in rows),'motion',collections.Counter(r['bake_mode'] for r in rows))
