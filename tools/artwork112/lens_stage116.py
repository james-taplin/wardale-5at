"""Standard custom MeshFilter + existing native DM3 MaterialGrabber bindings.

Remove only front MeshGrabberFilter components so import cannot replace the
conforming author-owned glass. Rear native meshes and all beam fields stay exact.
"""
from pathlib import Path
import sys,json,hashlib,copy,shutil,zlib,argparse
import numpy as np
R=Path(__file__).resolve().parents[2];P=R/'reference/cp116_flush_lenses';sys.path[:0]=[str(R/'tools/artwork112'),str(R/'tools/asset_reader')]
from paint_export import extract
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
ref=lambda i:dict(m_FileID=0,m_PathID=i)

def mesh_tree(template,v,n,uv,tri,name):
 t=copy.deepcopy(template.read_typetree());v=v.astype('f4');n=n.astype('f4');uv=uv.astype('f4');p=v[tri].astype('f8');q=uv[tri].astype('f8');a=p[:,1]-p[:,0];b=p[:,2]-p[:,0];d=q[:,1]-q[:,0];e=q[:,2]-q[:,0];det=d[:,0]*e[:,1]-d[:,1]*e[:,0];assert (abs(det)>1e-14).all();s=(a*e[:,1,None]-b*d[:,1,None])/det[:,None];w=(b*d[:,0,None]-a*e[:,0,None])/det[:,None];tan=np.zeros(v.shape);bit=np.zeros(v.shape)
 for k in range(3):np.add.at(tan,tri[:,k],s);np.add.at(bit,tri[:,k],w)
 tan-=n*np.sum(tan*n,1)[:,None];tan/=np.linalg.norm(tan,axis=1)[:,None];tangent=np.c_[tan,np.where(np.sum(np.cross(n,tan)*bit,1)<0,-1.,1.)];payload=np.c_[v,n,tangent,uv].astype('<f4');channels=[dict(stream=0,offset=0,format=0,dimension=0)for _ in t['m_VertexData']['m_Channels']]
 for i,offset,dim in [(0,0,3),(1,12,3),(2,24,4),(4,40,2)]:channels[i]=dict(stream=0,offset=offset,format=0,dimension=dim)
 center=(v.min(0)+v.max(0))/2;extent=(v.max(0)-v.min(0))/2;bounds=dict(m_Center=dict(zip('xyz',map(float,center))),m_Extent=dict(zip('xyz',map(float,extent))));t['m_Name']=name;t['m_VertexData'].update(m_VertexCount=len(v),m_Channels=channels,m_DataSize=payload.tobytes());t['m_IndexFormat']=0;t['m_IndexBuffer']=tri.astype('<u2').tobytes();sub=copy.deepcopy(t['m_SubMeshes'][0]);sub.update(firstByte=0,indexCount=tri.size,baseVertex=0,firstVertex=0,vertexCount=len(v),localAABB=bounds);t['m_SubMeshes']=[sub];t['m_LocalAABB']=bounds;t['m_StreamData']=dict(offset=0,size=0,path='');return t

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--source',type=Path,required=True);parser.add_argument('--sha',required=True);args=parser.parse_args();source=args.source;assert hashlib.sha256(source.read_bytes()).hexdigest()==args.sha;out=R/'build_out/artwork116_flush_lenses';assert not out.exists()
 E,O,T,tr,w,filters,extract_mesh=extract(source);before={i:x.get_raw_data()for i,x in O.items()};worlds={g:w(t)for g,t in tr.items()};data={x['name']:x for x in json.loads((P/'glass-world.json').read_text())['meshes']};old=json.loads((R/'build_out/artwork106_part1_integrated/lens-receipt.json').read_text());rows=[r for r in old['lenses']if r['fitted_mount']];active={r['renderer']for r in old['heads']};asset=next(iter(O.values())).assets_file;added=[];removed=[];changed=set();proof=[];template=O[-5013787014341487435]
 def classname(i):
  obj=T(i);script=obj.get('m_Script',{}).get('m_PathID');return T(script).get('m_ClassName','')if script else''
 for row in rows:
  mount=row['fitted_mount'].replace('_red_','_white_');d=data[mount];go=T(row['renderer'])['m_GameObject']['m_PathID'];matrix=worlds[go];inverse=np.linalg.inv(matrix);world_positions=np.asarray(d['positions']);world_normals=np.asarray(d['normals']);layer=0. if row['renderer']in active else .001;world_positions=world_positions-world_normals*layer;v=world_positions@inverse[:3,:3].T+inverse[:3,3];n=world_normals@matrix[:3,:3];n/=np.linalg.norm(n,axis=1,keepdims=True);uv=np.asarray(d['uv0']);triangles=np.asarray(d['triangles']);name='5AT authored flush glass '+str(row['renderer']);mid=int.from_bytes(hashlib.sha256(name.encode()).digest()[:8],'little',signed=True);assert mid not in O
  tree=mesh_tree(template,v,n,uv,triangles,name);obj=copy.copy(template);obj.path_id=mid;obj.data=None;obj.assets_file=asset;obj.save_typetree(tree);asset.objects[mid]=obj;O[mid]=obj;added.append(mid)
  mf=copy.deepcopy(T(row['filter']));mf['m_Mesh']=ref(mid);O[row['filter']].save_typetree(mf);changed.add(row['filter']);g=copy.deepcopy(T(go));drop=[p['component']['m_PathID']for p in g['m_Component']if O[p['component']['m_PathID']].type.name=='MonoBehaviour'and classname(p['component']['m_PathID'])=='MeshGrabberFilter'];assert len(drop)==1;g['m_Component']=[p for p in g['m_Component']if p['component']['m_PathID']not in drop];O[go].save_typetree(g);changed.add(go);removed.extend(drop)
  proof.append(dict(renderer=row['renderer'],filter=row['filter'],mesh=mid,mount=mount,vertices=len(v),triangles=len(triangles),active_light_renderer=row['renderer']in active,cosmetic_layer_offset_mm=layer*1000,beam_transform_unchanged=True))
 ab=next(i for i,x in O.items()if x.type.name=='AssetBundle');bundle=T(ab);bundle=copy.deepcopy(bundle);bundle['m_PreloadTable']=[p for p in bundle['m_PreloadTable']if p['m_PathID']not in removed]+[ref(i)for i in added];assert len(bundle['m_Container'])==1;bundle['m_Container'][0][1]['preloadSize']=len(bundle['m_PreloadTable']);O[ab].save_typetree(bundle);changed.add(ab)
 for i in removed:del asset.objects[i];del O[i]
 package=out/'Wardale 5AT';shutil.copytree(source.parent,package);file=package/'ccl_bundle';file.write_bytes(next(iter(E.files.values())).save(packer=(67,65)))
 V=UnityPy.load(str(file));VO={x.path_id:x for x in V.objects}
 for i,raw in before.items():
  if i not in changed and i not in removed:assert VO[i].get_raw_data()==raw,('Undeclared change',i)
 for row in proof:
  h=MeshHandler(VO[row['mesh']].read());h.process();assert len(h.m_Vertices)==row['vertices']and np.isfinite(np.asarray(h.m_Vertices)).all();assert h.m_UV0 and h.m_Tangents
 assert all(i not in VO for i in removed);crc=0
 for f in next(iter(V.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader')else f.bytes,crc)
 report=dict(status='conforming_front_glass_staged_requires_native_light_and_visual_review',candidate=str(file),sha256=hashlib.sha256(file.read_bytes()).hexdigest(),crc=crc,added_meshes=added,removed_front_mesh_grabbers=removed,changed_ids=sorted(changed),native_DM3_material_bindings_retained=True,no_native_geometry_or_textures_copied=True,all_other_objects_and_old_AO_exact=True,proof=proof)
 (out/'lens-receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in ['proof','added_meshes','changed_ids','removed_front_mesh_grabbers']}))
if __name__=='__main__':main()
