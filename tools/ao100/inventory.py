from pathlib import Path
import sys,json,collections,hashlib
import numpy as np
R=Path(r'B:\GitHub repo\ccl_5AT');sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
B=Path(r'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT\ccl_bundle'); E=UnityPy.load(str(B));O={o.path_id:o for o in E.objects}; C={}
def tr(i):
 if i not in C:C[i]=O[i].read_typetree()
 return C[i]
def name(i):return 'external:'+str(i) if i not in O else (tr(i).get('m_Name') or tr(i).get('m_ParsedForm',{}).get('m_Name','')) if i else None
mats=[]
for o in E.objects:
 if o.type.name!='Material':continue
 t=tr(o.path_id);p=t['m_SavedProperties']; maps={k:dict(texture=name(v['m_Texture']['m_PathID']),texture_id=v['m_Texture']['m_PathID'],scale=v['m_Scale'],offset=v['m_Offset']) for k,v in p['m_TexEnvs']}
 mats.append(dict(id=o.path_id,name=t['m_Name'],shader=name(t['m_Shader']['m_PathID']),keywords=t['m_ShaderKeywords'],floats=dict(p['m_Floats']),colors=dict(p['m_Colors']),maps=maps))
meshes=[]
for o in E.objects:
 if o.type.name!='Mesh':continue
 mh=MeshHandler(o.read());mh.process();v=np.array(mh.m_Vertices); uv=np.array(mh.m_UV0) if mh.m_UV0 else np.empty((0,2));tris=np.concatenate([np.array(x,dtype=np.int32).reshape(-1,3) for x in mh.get_triangles()])
 area=np.linalg.norm(np.cross(v[tris[:,1]]-v[tris[:,0]],v[tris[:,2]]-v[tris[:,0]]),axis=1)*.5
 good=area>1e-12
 data=dict(id=o.path_id,name=name(o.path_id),vertices=len(v),triangles=len(tris),area=float(area.sum()),nondegenerate=int(good.sum()),uv_sets=[i for i in range(8) if getattr(mh,'m_UV'+str(i))])
 if len(uv)==len(v) and len(tris) and good.any():
  u=uv[tris];ab=u[:,1]-u[:,0];ac=u[:,2]-u[:,0];a=np.abs(ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0])*.5; density=2048*np.sqrt(a[good]/area[good])
  data.update(nonfinite=int((~np.isfinite(uv)).any(axis=1).sum()),uv_range=[uv.min(axis=0).tolist(),uv.max(axis=0).tolist()],collapsed_uv_nondegenerate=int(((a<1e-16)&good).sum()),density_2048_percentiles=np.percentile(density,[0,10,50,90,100]).tolist(),summed_uv_area=float(a.sum()))
 meshes.append(data)
result=dict(bundle=str(B),sha256=hashlib.sha256(B.read_bytes()).hexdigest(),materials=mats,meshes=meshes)
(R/'reference/cp100_geometry_ao/material-uv-inventory.json').write_text(json.dumps(result,indent=2))
print('materials',len(mats),'meshes',len(meshes));print('shaders',collections.Counter(x['shader'] for x in mats));print('nonfinite meshes',sum(bool(x.get('nonfinite')) for x in meshes));print('candidate surfaces',[(m['name'],m.get('density_2048_percentiles'),m.get('uv_range'),m['area']) for m in meshes if any(x in m['name'] for x in ['cab_shell','boiler','frame','wheel_driver','coupling_rod'])][:18]);print('atlas AO',[(m['name'],m['shader'],m['maps'].get('_OcclusionMap')) for m in mats if m['name'] in ['5AT_engine_surface','5AT_tender_surface','5AT_cab_surface']])



# Actual renderer owners, rather than unreferenced mesh dependencies.
G={i:tr(i) for i,o in O.items() if o.type.name=='GameObject'}
T={tr(i)['m_GameObject']['m_PathID']:(i,tr(i)) for i,o in O.items() if o.type.name=='Transform'}
def parent(g):return tr(T[g][1]['m_Father']['m_PathID'])['m_GameObject']['m_PathID'] if T[g][1]['m_Father']['m_PathID'] else 0
def path(g):return (path(parent(g))+'/' if parent(g) else '')+G[g]['m_Name']
def matrix(g):
 t=T[g][1];q=t['m_LocalRotation'];x,y,z,w=[q[k] for k in 'xyzw'];p=t['m_LocalPosition'];s=t['m_LocalScale'];m=np.eye(4);m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])@np.diag([s[k] for k in 'xyz']);m[:3,3]=[p[k] for k in 'xyz'];return matrix(parent(g))@m if parent(g) else m
mf={tr(i)['m_GameObject']['m_PathID']:tr(i)['m_Mesh']['m_PathID'] for i,o in O.items() if o.type.name=='MeshFilter'}
rr=[]
for i,o in O.items():
 if o.type.name!='MeshRenderer':continue
 t=tr(i);g=t['m_GameObject']['m_PathID'];m=mf.get(g)
 if not m:continue
 rr.append(dict(renderer_id=i,go=g,path=path(g),mesh_id=m,mesh=name(m),materials=[x['m_PathID'] for x in t['m_Materials']],matrix=matrix(g).tolist(),enabled=t.get('m_Enabled')))
result['renderers']=rr
(R/'reference/cp100_geometry_ao/material-uv-inventory.json').write_text(json.dumps(result,indent=2))
print('shader corrected',collections.Counter(x['shader'] for x in mats))
print('roots',collections.Counter(x['path'].split('/')[0] for x in rr))
print('selected actual renderers',[(x['path'],x['mesh']) for x in rr if any(y in x['path'] for y in ['/cab_shell','/boiler','/driver','/coupling_rod','/mainframe'])][:35])

