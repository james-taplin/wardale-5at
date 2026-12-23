from pathlib import Path
import sys,json,numpy as np
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools/polish129'));from author_core import *
P=R/'reference/cp130_zfight';s=Stage(R/'build_out/polish130_zfight/Wardale 5AT');inv=json.loads((R/'reference/cp129_polish/ao_clearance_v2/geometry-inventory.json').read_text());C=np.array([[1,0,0],[0,0,1],[0,1,0]],float)
for lod in range(3):
 verts=[];faces=[];normals=[];uvs=[];offset=0;receivers=[];context=[]
 for row in inv['renderers']:
  if row['vehicle']!='engine' or lod not in row['lod_levels'] or row['bake_mode']!='fixed':continue
  mid=s.o[row['mesh_filter_id']].read_typetree()['m_Mesh']['m_PathID'];obj,h,a,parts=s.decode(mid);m=np.array(row['matrix']);v=a[0]@m[:3,:3].T+m[:3,3];tri=np.concatenate(parts);mask=np.repeat(row['submesh_occluder'],[len(p)for p in parts]);ns=a[1]@np.linalg.inv(m[:3,:3])@C.T;ns/=np.maximum(np.linalg.norm(ns,axis=1)[:,None],1e-20);uv=np.full((len(tri),3,2),-2,dtype='f4')
  if '/cab_shell/' in row['path'] and 'slot_1_'in row['path']:
   receiver=np.max(abs(v[tri][:,:,1]-1.4),axis=1)<2e-6;assert receiver.sum()==10;uv[receiver]=a[6][tri[receiver],:2];assert np.all(a[6][tri[receiver],2]==lod+1);receivers.append(dict(path=row['path'],triangles=10,uv=uv[receiver].tolist()))
  if np.linalg.det(C@m[:3,:3])<0:tri=tri[:,[0,2,1]];uv=uv[:,[0,2,1]]
  verts.extend((v@C.T).tolist());faces.extend((tri[mask]+offset).tolist());normals.extend(ns[tri[mask]].reshape(-1,3).tolist());uvs.extend(uv[mask].reshape(-1,2).tolist());offset+=len(v);context.append(row['path'])
 assert len(receivers)==1
 np.savez_compressed(P/f'floor-bake-{lod}.npz',vertices=np.array(verts,dtype='f4'),faces=np.array(faces,dtype='i4'),normals=np.array(normals,dtype='f4'),uv=np.array(uvs,dtype='f4'))
 (P/f'floor-bake-{lod}.json').write_text(json.dumps(dict(lod=lod,receiver=receivers,context=context,source_sha256='32d71fe0fc068cd64fa41e289b9d3f14e0619eee501f3d4812e434e424dade4a'),indent=2));print(lod,len(faces),flush=True)
