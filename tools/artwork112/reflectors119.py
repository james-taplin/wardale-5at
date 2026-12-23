"""Dark silver front reflectors: existing material, authored curved glass geometry.

Four shallow backing plates sit 2mm behind the active flush lenses. No beam,
control, physics, native DM3 glass binding, existing UV or AO data changes.
"""
from pathlib import Path
import sys,json,copy,hashlib,shutil,zlib
import numpy as np
R=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(R/'tools/artwork112'),str(R/'tools/asset_reader')]
from paint_export import extract
from lens_stage116 import mesh_tree
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
ref=lambda i:dict(m_FileID=0,m_PathID=i)

def main():
 source=R/'build_out/artwork118_front_paint/Wardale 5AT/ccl_bundle'
 assert hashlib.sha256(source.read_bytes()).hexdigest()=='839a51ba43df2ad2ec4b9ecb883e7b985921623d2c3ff3d8cc6f695a27fdfb2c'
 out=R/'build_out/artwork122_dark_reflectors';assert not out.exists()
 E,O,T,tr,world,filters,extract_mesh=extract(source);before={i:x.get_raw_data()for i,x in O.items()};asset=next(iter(O.values())).assets_file;changed=set();added=[]
 material=next(i for i,x in O.items()if x.type.name=='Material'and T(i).get('m_Name')=='Polish_steel_dark')
 def new(name,template,tree):
  i=int.from_bytes(hashlib.sha256(('5AT reflector119/'+name).encode()).digest()[:8],'little',signed=True);assert i not in O
  x=copy.copy(O[template]);x.path_id=i;x.data=None;x.assets_file=asset;x.save_typetree(tree);O[i]=x;asset.objects[i]=x;added.append(i);return i
 proof=[];seen=set()
 rows=json.loads((R/'build_out/artwork116_flush_lenses/lens-receipt.json').read_text())['proof']
 for row in rows:
  mount=row['mount']
  # Native source-head geometry belongs to a hidden light controller branch.
  # Use the permanent visible cosmetic lamp branch for an unlit reflector.
  if row['active_light_renderer']or mount in seen:continue
  seen.add(mount);rid=row['renderer'];go=T(rid)['m_GameObject']['m_PathID'];tid=tr[go];parent=T(tid)['m_Father']['m_PathID'];matrix=world(tid)
  h=MeshHandler(O[row['mesh']].read());h.process();v=np.asarray(h.m_Vertices)[:,:3];n=np.asarray(h.m_Normals)[:,:3];normal_world=n@np.linalg.inv(matrix[:3,:3]);normal_world/=np.linalg.norm(normal_world,axis=1,keepdims=True);v-=normal_world@np.linalg.inv(matrix[:3,:3]).T*.001
  triangles=np.asarray(h.get_triangles()[0]).reshape(-1,3);mid=new(mount+' mesh',row['mesh'],mesh_tree(O[row['mesh']],v,n,np.asarray(h.m_UV0)[:,:2],triangles,'5AT dark silver reflector '+mount))
  gt=copy.deepcopy(T(go));gt['m_Name']='5AT dark silver reflector '+mount;gt['m_IsActive']=True;gt['m_Component']=[];gid=new(mount+' GO',go,gt)
  tt=copy.deepcopy(T(tid));tt['m_GameObject']=ref(gid);tt['m_Children']=[];nt=new(mount+' transform',tid,tt)
  ft=copy.deepcopy(T(row['filter']));ft['m_GameObject']=ref(gid);ft['m_Mesh']=ref(mid);nf=new(mount+' filter',row['filter'],ft)
  rt=copy.deepcopy(T(rid));rt['m_GameObject']=ref(gid);rt['m_Enabled']=True;rt['m_Materials']=[ref(material)];rt['m_CastShadows']=0;nr=new(mount+' renderer',rid,rt)
  gt['m_Component']=[dict(component=ref(i))for i in [nt,nf,nr]];O[gid].save_typetree(gt)
  pt=copy.deepcopy(T(parent));pt['m_Children'].append(ref(nt));O[parent].save_typetree(pt);changed.add(parent)
  # Update cache for parents receiving more than one reflector.
  T(parent)['m_Children']=pt['m_Children']
  proof.append(dict(mount=mount,renderer=nr,material=material,depth_behind_active_glass_mm=2,depth_behind_visible_cosmetic_glass_mm=1))
 assert len(proof)==4
 ab=next(i for i,x in O.items()if x.type.name=='AssetBundle');bt=copy.deepcopy(T(ab));bt['m_PreloadTable'] += [ref(i)for i in added];bt['m_Container'][0][1]['preloadSize']=len(bt['m_PreloadTable']);O[ab].save_typetree(bt);changed.add(ab)
 package=out/'Wardale 5AT';shutil.copytree(source.parent,package);file=package/'ccl_bundle';file.write_bytes(next(iter(E.files.values())).save(packer=(67,65)))
 V=UnityPy.load(str(file));VO={x.path_id:x for x in V.objects}
 assert all(VO[i].get_raw_data()==raw for i,raw in before.items()if i not in changed)
 # Reject any locally dangling reference introduced by this delta.
 def check(t):
  if isinstance(t,dict):
   if set(t)=={'m_FileID','m_PathID'}and t['m_FileID']==0 and t['m_PathID']:assert t['m_PathID']in VO, t
   else:
    for value in t.values():check(value)
  elif isinstance(t,(list,tuple)):
   for value in t:check(value)
 for i in added+list(changed):check(VO[i].read_typetree())
 crc=0
 for f in next(iter(V.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader')else f.bytes,crc)
 report=dict(status='native preview pending',sha256=hashlib.sha256(file.read_bytes()).hexdigest(),crc=crc,all_other_objects_exact=True,existing_material='Polish_steel_dark',proof=proof,added=added,changed=sorted(changed))
 (out/'reflector-receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in ['proof','added','changed']}))

if __name__=='__main__':main()
