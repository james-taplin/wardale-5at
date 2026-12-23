"""Extract the exact Part1 paint pilot and locked Layout2 donor surfaces."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
R=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(R/'tools/asset_reader'),str(R/'tools/artwork106')]
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
from stage_lenses import qmatrix
P=R/'reference/cp112_part2';P.mkdir(exist_ok=True)

def extract(path):
 e=UnityPy.load(str(path));o={x.path_id:x for x in e.objects};cache={};worlds={}
 def t(i):
  if i not in cache:cache[i]=o[i].read_typetree()
  return cache[i]
 ts={i:t(i)for i,x in o.items()if x.type.name=='Transform'};bygo={v['m_GameObject']['m_PathID']:i for i,v in ts.items()}
 def world(i):
  if not i:return np.eye(4)
  if i not in worlds:
   v=ts[i];m=np.eye(4);q=np.array([v['m_LocalRotation'][k]for k in 'xyzw']);q/=np.linalg.norm(q);m[:3,:3]=qmatrix(q)@np.diag([v['m_LocalScale'][k]for k in 'xyz']);m[:3,3]=[v['m_LocalPosition'][k]for k in 'xyz'];worlds[i]=world(v['m_Father']['m_PathID'])@m
  return worlds[i]
 filters={t(i)['m_GameObject']['m_PathID']:(i,t(i)['m_Mesh']['m_PathID'])for i,x in o.items()if x.type.name=='MeshFilter'}
 def mesh(mid,matrix):
  h=MeshHandler(o[mid].read());h.process();v=np.asarray(h.m_Vertices)[:,:3];n=np.asarray(h.m_Normals)[:,:3]
  return dict(vertices=v@matrix[:3,:3].T+matrix[:3,3],normals=n@np.linalg.inv(matrix[:3,:3]),uv0=np.asarray(h.m_UV0)if h.m_UV0 else np.zeros((len(v),0)),uv1=np.asarray(h.m_UV1)if h.m_UV1 else np.zeros((len(v),0)),triangles=np.concatenate([np.asarray(a).reshape(-1,3)for a in h.get_triangles()]),counts=np.array([np.asarray(a).size//3 for a in h.get_triangles()]))
 return e,o,t,bygo,world,filters,mesh

def main():
 source=R/'build_out/artwork106_part1_integrated/Wardale 5AT/ccl_bundle';assert hashlib.sha256(source.read_bytes()).hexdigest()=='02894cd3a74bc05c0cade4516f90def56a56fdab977a27f6e0b2e38e3669b51d'
 e,o,t,tr,w,filters,mesh=extract(source);rows=[];material_id=next(i for i,x in o.items()if x.type.name=='Material'and t(i)['m_Name']=='5AT_engine_surface')
 for i,x in o.items():
  if x.type.name!='MeshRenderer':continue
  v=t(i);go=v['m_GameObject']['m_PathID'];name=t(go)['m_Name']
  if not(name.startswith('Artwork106 heater casings LOD')or name.startswith('Artwork106_front_shell_LOD')):continue
  fid,mid=filters[go];mat=w(tr[go]);data=mesh(mid,mat);file=P/(str(mid)+'-paint.npz');np.savez_compressed(file,**data)
  rows.append(dict(renderer=i,go=go,name=name,filter=fid,mesh=mid,file=str(file),matrix=mat.tolist(),old_materials=v['m_Materials'],vertices=len(data['vertices']),triangles=len(data['triangles']),kind='boiler'if 'casings' in name else 'fairing'))
 baseline=R/'build_out/release101_beta/Wardale 5AT/ccl_bundle';be,bo,bt,btr,bw,bfilters,bmesh=extract(baseline);donors=[]
 for part,mid in [('boiler',8580278482493685470),('fairing',-7113833247921116513)]:
  go=next(g for g,(_,m)in bfilters.items()if m==mid);matrix=bw(btr[go]);data=bmesh(mid,matrix);file=P/(part+'-donor.npz');np.savez_compressed(file,**data);donors.append(dict(kind=part,mesh=mid,file=str(file),matrix=matrix.tolist(),vertices=len(data['vertices']),triangles=len(data['triangles']),bounds=[data['vertices'].min(0).tolist(),data['vertices'].max(0).tolist()]))
 material=t(material_id);props=material['m_SavedProperties'];texture_names={i:t(i)['m_Name']for i,x in o.items()if x.type.name=='Texture2D'}
 textures={k:dict(name=texture_names.get(v['m_Texture']['m_PathID']),scale=v['m_Scale'],offset=v['m_Offset'])for k,v in props['m_TexEnvs']}
 report=dict(source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),body_material=material_id,body_shader=material['m_Shader'],body_keywords=material['m_ShaderKeywords'],body_floats=props['m_Floats'],textures=textures,rows=rows,donors=donors,scope='Paint UV pilot only. Original Layout2 sheets unchanged; independent AO channel remains separate.')
 assert len(rows)==6
 (P/'paint-input.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(rows=[{k:r[k]for k in ['name','vertices','triangles']}for r in rows],donors=donors,textures=textures),indent=2))
if __name__=='__main__':main()
