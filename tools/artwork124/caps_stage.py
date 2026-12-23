"""Add the fitted black polymer tread caps using existing native LOD/damage/collision paths."""
from pathlib import Path
import sys,json,copy,hashlib,shutil,argparse
import numpy as np
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'tools/artwork112'),str(R/'tools/artwork124')]
from paint_export import extract
from mesh_tools import *
import UnityPy

def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',default='artwork124_front_caps');args=p.parse_args();source=args.source;out=R/'build_out'/args.out;assert not out.exists()
 E,O,T,tr,W,filters,mesh=extract(source);before={i:o.get_raw_data()for i,o in O.items()};changed=set();added=[]
 def save(i,t):O[i].save_typetree(t);changed.add(i)
 def add(label,template,t):
  i=add_object(O,template,label,t);added.append(i);return i
 data=json.loads((R/'reference/cp124_front_finish/tread_caps.json').read_text());assert data['source_sha256']=='872df17d1e3b63ec2281c5c3393a9623ae66974f505e9f95e1893ae88b44f95b'
 mat_template=next(i for i,o in O.items()if o.type.name=='Material'and T(i).get('m_Name')=='Polish_rubber');material=copy.deepcopy(T(mat_template));material['m_Name']='5AT124 black plastic treads';props=material['m_SavedProperties'];props['m_Colors']=[(k,dict(r=.012,g=.014,b=.016,a=1))if k=='_Color'else(k,v)for k,v in props['m_Colors']];props['m_Floats']=[(k,0. if k=='_Metallic'else .18 if k=='_Glossiness'else v)for k,v in props['m_Floats']];material_id=add('black plastic material',mat_template,material)
 front_go=next(i for i,o in O.items()if o.type.name=='GameObject'and T(i).get('m_Name')=='Artwork106_front_shell_LOD0');tf=tr[front_go];parent=T(tf)['m_Father']['m_PathID'];parent_value=copy.deepcopy(T(parent));template_mf,template_mesh=filters[front_go];template_mr=next(i for i,o in O.items()if o.type.name=='MeshRenderer'and T(i)['m_GameObject']['m_PathID']==front_go)
 lod_id=next(i for i,o in O.items()if o.type.name=='LODGroup'and any(q['renderer']['m_PathID']==template_mr for l in T(i)['m_LODs']for q in l['renderers']));lod=copy.deepcopy(T(lod_id));handler_id=next(i for i,o in O.items()if o.type.name=='MonoBehaviour'and'materialSwaps'in T(i)and any(any(p['m_PathID']==front_go for p in g['affectedGameObjects'])for g in T(i)['materialSwaps']));handler=copy.deepcopy(T(handler_id));burnt_group=next(g for g in handler['materialSwaps']if any(p['m_PathID']==front_go for p in g['affectedGameObjects']));proof=[];meshes=[]
 for row in data['lods']:
  level=row['lod'];label='plastic treads LOD'+str(level);go=copy.deepcopy(T(front_go));go['m_Name']=row['name'];go['m_IsActive']=True;go['m_Component']=[];gid=add(label+'/GO',front_go,go)
  transform=copy.deepcopy(T(tf));transform.update(m_GameObject=ref(gid),m_Father=ref(parent),m_Children=[],m_LocalPosition=dict(x=0.,y=0.,z=0.),m_LocalRotation=dict(x=0.,y=0.,z=0.,w=1.),m_LocalScale=dict(x=1.,y=1.,z=1.));tid=add(label+'/transform',tf,transform)
  mesh_id=add(label+'/mesh',template_mesh,copy.deepcopy(T(template_mesh)));attrs={0:np.asarray(row['vertices'],dtype='f4'),1:np.asarray(row['normals'],dtype='f4'),2:np.asarray(row['tangents'],dtype='f4'),4:np.asarray(row['uv0'],dtype='f4'),6:np.zeros((len(row['vertices']),3),dtype='f4')};write_mesh(O[mesh_id],attrs,[np.asarray(row['triangles'],dtype='i4')],row['name']);meshes.append(mesh_id)
  ft=copy.deepcopy(T(template_mf));ft.update(m_GameObject=ref(gid),m_Mesh=ref(mesh_id));fid=add(label+'/filter',template_mf,ft)
  rt=copy.deepcopy(T(template_mr));rt.update(m_GameObject=ref(gid),m_Materials=[ref(material_id)]);rid=add(label+'/renderer',template_mr,rt)
  go['m_Component']=[dict(component=ref(i))for i in [tid,fid,rid]];O[gid].save_typetree(go);parent_value['m_Children'].append(ref(tid));lod['m_LODs'][level]['renderers'].append(dict(renderer=ref(rid)));burnt_group['affectedGameObjects'].append(ref(gid));proof.append(dict(lod=level,go=gid,mesh=mesh_id,renderer=rid,triangles=len(row['triangles']),material=material_id))
 save(parent,parent_value);save(lod_id,lod);save(handler_id,handler)
 # The same authored cap is the native walk/items receiver. Existing collision
 # geometry/categories/materials remain unchanged, with new caps added locally.
 collision=[]
 for purpose in ['walk','items']:
  existing=next(i for i,o in O.items()if o.type.name=='GameObject'and T(i).get('m_Name')=='Artwork106 front shell '+purpose+' collider');et=tr[existing];pid=T(et)['m_Father']['m_PathID'];cid=next(c['component']['m_PathID']for c in T(existing)['m_Component']if O[c['component']['m_PathID']].type.name=='MeshCollider');label='plastic tread '+purpose+' collision';go=copy.deepcopy(T(existing));go['m_Name']='Artwork124 plastic tread '+purpose+' collider';go['m_Component']=[];gid=add(label+'/GO',existing,go);tt=copy.deepcopy(T(et));tt.update(m_GameObject=ref(gid),m_Children=[]);tid=add(label+'/transform',et,tt);ct=copy.deepcopy(T(cid));ct.update(m_GameObject=ref(gid),m_Mesh=ref(meshes[0]));nc=add(label+'/collider',cid,ct);go['m_Component']=[dict(component=ref(i))for i in [tid,nc]];O[gid].save_typetree(go);pt=copy.deepcopy(T(pid));pt['m_Children'].append(ref(tid));save(pid,pt);collision.append(dict(purpose=purpose,collider=nc,mesh=meshes[0]))
 ab=next(i for i,o in O.items()if o.type.name=='AssetBundle');bt=copy.deepcopy(T(ab));bt['m_PreloadTable'] += [ref(i)for i in added];bt['m_Container'][0][1]['preloadSize']=len(bt['m_PreloadTable']);save(ab,bt)
 package=out/'Wardale 5AT';shutil.copytree(source.parent,package);file=package/'ccl_bundle';file.write_bytes(next(iter(E.files.values())).save(packer=(67,65)));V=UnityPy.load(str(file));VO={o.path_id:o for o in V.objects};assert all(VO[i].get_raw_data()==raw for i,raw in before.items()if i not in changed)
 report=dict(status='caps_staged_native_visual_collision_and_damage_review_pending',sha256=hashlib.sha256(file.read_bytes()).hexdigest(),crc=crc(V),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),changed_ids=sorted(changed),added_ids=added,rows=proof,colliders=collision,all_existing_meshes_controls_and_textures_exact=True)
 (out/'caps-receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in ['changed_ids','added_ids']}),flush=True)

if __name__=='__main__':main()
