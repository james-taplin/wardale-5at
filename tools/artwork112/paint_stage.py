"""Stage the six NEW meshes' paint coordinates and existing body bindings only."""
from pathlib import Path
import sys,json,copy,hashlib,shutil,zlib,argparse
import numpy as np
R=Path(__file__).resolve().parents[2];P=R/'reference/cp112_part2'
sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler

def stage_mesh(obj,basis):
 before=obj.read_typetree();after=copy.deepcopy(before);h=MeshHandler(obj.read());h.process()
 parts=[np.asarray(x).reshape(-1,3)for x in h.get_triangles()];tri=np.concatenate(parts);sources=basis['sources'];nt=basis['triangles'];uv=basis['uv0'];uv1=basis['uv1'];count=len(h.m_Vertices)
 assert np.array_equal(sources[:count],np.arange(count))and np.array_equal(sources[nt],tri)
 assert uv.shape==(len(sources),2)and uv1.shape==(len(sources),2),'Expected two float components for both declared paint UV channels'
 assert np.isfinite(uv).all()and np.isfinite(uv1).all()and uv.min()>=0 and uv.max()<=1,'Paint coordinates outside locked atlas'
 v=np.asarray(h.m_Vertices)[sources,:3];n=np.asarray(h.m_Normals)[sources,:3];points=v[nt];tex=uv[nt].astype('f8');e1=points[:,1]-points[:,0];e2=points[:,2]-points[:,0];a=tex[:,1]-tex[:,0];b=tex[:,2]-tex[:,0];det=a[:,0]*b[:,1]-a[:,1]*b[:,0];valid=np.abs(det)>1e-14
 tangent=np.zeros_like(v);bitangent=np.zeros_like(v);td=np.zeros_like(e1);bd=np.zeros_like(e1)
 td[valid]=(e1[valid]*b[valid,1,None]-e2[valid]*a[valid,1,None])/det[valid,None];bd[valid]=(e2[valid]*a[valid,0,None]-e1[valid]*b[valid,0,None])/det[valid,None]
 area=np.linalg.norm(np.cross(e1,e2),axis=1)
 for c in range(3):np.add.at(tangent,nt[:,c],td*area[:,None]);np.add.at(bitangent,nt[:,c],bd*area[:,None])
 tangent-=n*np.sum(tangent*n,axis=1)[:,None];length=np.linalg.norm(tangent,axis=1);fallback=length<1e-10
 helper=np.tile([0.,1.,0.],(len(v),1));helper[np.abs(n[:,1])>.9]=[1.,0.,0.];tangent[fallback]=np.cross(helper[fallback],n[fallback]);tangent/=np.maximum(np.linalg.norm(tangent,axis=1,keepdims=True),1e-20)
 tan=np.c_[tangent,np.where(np.sum(np.cross(n,tangent)*bitangent,axis=1)<0,-1.,1.)].astype('<f4')
 payload=np.c_[tan,uv,uv1].astype('<f4');vd=before['m_VertexData'];channels=vd['m_Channels'];streams=h.get_streams(h.src.m_VertexData.m_Channels,count);raw=bytes(h.src.m_VertexData.m_DataSize);blocks=[];next_stream=0
 for i,s in enumerate(streams):
  if not s.stride:continue
  assert i==next_stream,'Sparse streams unsupported'
  records=np.frombuffer(raw[s.offset:s.offset+s.stride*count],np.uint8).reshape(count,s.stride)[sources].copy();blocks.append(records.tobytes());blocks.append(bytes((-records.nbytes)%16));next_stream=i+1
 assert next_stream<4
 blocks.append(payload.tobytes());blocks.append(bytes((-payload.nbytes)%16))
 for channel,offset,dimension in [(2,0,4),(4,16,2),(5,24,2)]:after['m_VertexData']['m_Channels'][channel]=dict(stream=next_stream,offset=offset,format=0,dimension=dimension)
 after['m_VertexData']['m_VertexCount']=len(sources);after['m_VertexData']['m_DataSize']=b''.join(blocks)
 if before.get('m_StreamData',{}).get('size',0):after['m_StreamData']=dict(offset=0,size=0,path='')
 wide=bool(before['m_IndexFormat'])or len(sources)>65535;after['m_IndexFormat']=int(wide);after['m_IndexBuffer']=nt.astype('<u4'if wide else'<u2').tobytes();offset=0;face=0
 for sub,part in zip(after['m_SubMeshes'],parts):
  ix=nt[face:face+len(part)].reshape(-1);sub.update(firstByte=offset,indexCount=len(ix),baseVertex=0,firstVertex=int(ix.min()),vertexCount=int(ix.max()-ix.min()+1));offset+=len(ix)*(4 if wide else 2);face+=len(part)
 obj.save_typetree(after)
 return dict(mesh=obj.path_id,original_vertices=count,vertices=len(sources),triangles=len(tri),tangent_fallback_vertices=int(fallback.sum()))

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--lod0-only',action='store_true');parser.add_argument('--kind',choices=['boiler','fairing']);parser.add_argument('--basis-suffix',default='projected');parser.add_argument('--output');parser.add_argument('--source',type=Path);parser.add_argument('--source-sha');args=parser.parse_args()
 inv=json.loads((P/'paint-input.json').read_text());source=args.source or Path(inv['source']);source_sha=args.source_sha or inv['source_sha256'];assert not args.source or args.source_sha,'Explicit source requires pinned hash';out=R/'build_out'/(args.output or ('artwork112_paint_uv_pilot_LOD0'if args.lod0_only else'artwork112_paint_uv_pilot'));assert out.parent==R/'build_out'and not out.exists();assert hashlib.sha256(source.read_bytes()).hexdigest()==source_sha
 if args.lod0_only:inv['rows']=[r for r in inv['rows']if r['name'].endswith('0')]
 if args.kind:inv['rows']=[r for r in inv['rows']if r['kind']==args.kind]
 E=UnityPy.load(str(source));O={x.path_id:x for x in E.objects};before={i:x.get_raw_data()for i,x in O.items()};changed=set();proof=[];bases={}
 for row in inv['rows']:
  basis=dict(np.load(P/(str(row['mesh'])+'-'+args.basis_suffix+'.npz')));bases[row['mesh']]=basis;proof.append(stage_mesh(O[row['mesh']],basis));changed.add(row['mesh'])
  v=O[row['renderer']].read_typetree();v['m_Materials']=[dict(m_FileID=0,m_PathID=inv['body_material'])];O[row['renderer']].save_typetree(v);changed.add(row['renderer'])
 package=out/'Wardale 5AT';shutil.copytree(source.parent,package);file=package/'ccl_bundle';file.write_bytes(next(iter(E.files.values())).save(packer=(67,65)))
 F=UnityPy.load(str(file));FO={x.path_id:x for x in F.objects}
 for i,raw in before.items():
  if i not in changed:assert FO[i].get_raw_data()==raw,('Unrelated object mutation',i)
 for row in inv['rows']:
  mid=row['mesh'];old=UnityPy.load(str(source));oldobj=next(x for x in old.objects if x.path_id==mid);a=MeshHandler(oldobj.read());a.process();b=MeshHandler(FO[mid].read());b.process();ot=np.concatenate([np.asarray(t).reshape(-1,3)for t in a.get_triangles()]);bt=np.concatenate([np.asarray(t).reshape(-1,3)for t in b.get_triangles()])
  for attr in ['m_Vertices','m_Normals','m_Colors','m_UV2','m_UV3','m_UV4','m_UV5','m_UV6','m_UV7']:
   x=getattr(a,attr,None);y=getattr(b,attr,None)
   if x:assert np.array_equal(np.asarray(x)[ot],np.asarray(y)[bt]),(mid,attr)
   else:assert not y,(mid,attr)
  assert np.array_equal(np.asarray(b.m_UV0),bases[mid]['uv0'])and np.array_equal(np.asarray(b.m_UV1),bases[mid]['uv1'])
 crc=0
 for f in next(iter(F.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader')else f.bytes,crc)
 result=dict(status='paint_UV_projection_pilot_requires_native_visual_and_footprint_review',lod0_only=args.lod0_only,source=str(source),source_sha256=source_sha,candidate=str(file),sha256=hashlib.sha256(file.read_bytes()).hexdigest(),crc=crc,changed_ids=sorted(changed),new_body_materials_or_textures=False,proof=proof,original_meshes_and_interactions_unchanged=True,all_new_mesh_geometry_normals_and_AO_attributes_exact=True)
 (out/'paint-receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
