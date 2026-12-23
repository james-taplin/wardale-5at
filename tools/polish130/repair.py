"""Minimal position-only repair of coincident contact faces; retain baked UVs and all behavior."""
from pathlib import Path
import sys,json,hashlib,shutil,copy,zlib
import numpy as np
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools/polish129'));from author_core import Stage,UnityPy,MeshHandler
PIN='e9d5085644485126a0785846eaa8f55b5e3e1230bf6cd1d33d7888ad8598b9d0';base=R/'build_out/polish129_ao_final';source=base/'Wardale 5AT';out=R/'build_out/polish130_zfight';proof=R/'reference/cp130_zfight'
assert hashlib.sha256((source/'ccl_bundle').read_bytes()).hexdigest()==PIN
s=Stage(source);edits=[];changed=set();floors={};before_floor={}
# Triangle clipping computes actual positive overlap, not just coincident plane counts.
def area(poly):
 p=np.array(poly);return abs(np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1)))*.5 if len(p)>2 else 0.
def intersect(a,b):
 p=list(a);b=np.array(b);signed=np.sum(b[:,0]*np.roll(b[:,1],-1)-b[:,1]*np.roll(b[:,0],-1));b=b if signed>0 else b[::-1]
 for c,d in zip(b,np.roll(b,-1,axis=0)):
  q=[]
  for u,v in zip(p,p[1:]+p[:1]):
   cu=(d[0]-c[0])*(u[1]-c[1])-(d[1]-c[1])*(u[0]-c[0]);cv=(d[0]-c[0])*(v[1]-c[1])-(d[1]-c[1])*(v[0]-c[0]);iu=cu>=-1e-12;iv=cv>=-1e-12
   if iu:q.append(u)
   if iu!=iv:q.append(u+(v-u)*cu/(cu-cv))
  p=q
  if not p:break
 return area(p)
def overlap(tris):return sum(intersect(a,b)for i,a in enumerate(tris)for b in tris[i+1:])
for row in s.rows:
 water='/Water glass enclosure ' in row['path'] and '/native_state_slot_0_' in row['path'];floor='/cab_shell/' in row['path']
 if not(water or floor):continue
 mid=s.o[row['mesh_filter_id']].read_typetree()['m_Mesh']['m_PathID'];obj,h,a,parts=s.decode(mid);m=np.array(row['matrix']);v=a[0].astype(float)@m[:3,:3].T+m[:3,3];old=v.copy();f=np.concatenate(parts);q=v[f]
 lod=2 if '/Visual LOD2/' in row['path'] else 1 if '/Visual LOD1/' in row['path'] else 0
 floorfaces=np.where((np.max(abs(q[:,:,1]-1.4),axis=1)<2e-6))[0] if floor else []
 if floor:before_floor.setdefault(lod,[]).extend(q[floorfaces][:,:,[0,2]])
 if water:
  mask=(abs(v[:,2]+2.73)<2e-6)&(abs(abs(v[:,0])-.411)<.02301)&((abs(v[:,1]-2.5)<.02301)|(abs(v[:,1]-2.98)<.02301));assert mask.sum()>32
  v[mask,2]-=.004
 elif 'slot_1_' in row['path']:
  ix=np.unique(f[floorfaces]);assert len(floorfaces)==10
  for k in ix:
   if abs(abs(v[k,0])-.62)<2e-6:v[k,0]=np.sign(v[k,0])*.65001
   if abs(v[k,2]+3.46)<2e-6:v[k,2]=-3.43999
   if abs(v[k,2]+1.87)<2e-6:v[k,2]=-1.89501
 if floor:floors.setdefault(lod,[]).extend(v[f[floorfaces]][:,:,[0,2]])
 mask=np.linalg.norm(v-old,axis=1)>1e-8
 if not mask.any():continue
 assert mid not in changed and mid not in s.collider_meshes
 local=a[0].copy();inv=np.linalg.inv(m);local[mask]=(v[mask]@inv[:3,:3].T+inv[:3,3]).astype('f4')
 tree=obj.read_typetree();raw=bytearray(tree['m_VertexData']['m_DataSize']);channels=tree['m_VertexData']['m_Channels'];ch=channels[0];assert ch['format']==0 and ch['dimension']==3
 streams=h.get_streams(h.src.m_VertexData.m_Channels,len(local));stream=streams[ch['stream']]
 for k in np.where(mask)[0]:
  pos=stream.offset+k*stream.stride+ch['offset'];raw[pos:pos+12]=local[k].astype('<f4').tobytes()
 tree['m_VertexData']['m_DataSize']=bytes(raw);obj.save_typetree(tree);changed.add(mid)
 cross=np.cross(local[f[:,1]]-local[f[:,0]],local[f[:,2]]-local[f[:,0]]);assert np.isfinite(local).all()and np.all(np.linalg.norm(cross,axis=1)>1e-12)
 edits.append(dict(mesh_id=mid,path=row['path'],vertices_moved=int(mask.sum()),max_displacement_m=float(np.linalg.norm(v-old,axis=1).max()),kind='water seating front face 4mm proud of backhead'if water else'floor panel shared boundaries trimmed; forward tread trim excluded'))
checks=[]
for lod in floors:
 before=overlap(before_floor[lod]);after=overlap(floors[lod]);assert before>.01 and after<1e-8,(lod,before,after)
 checks.append(dict(lod=lod,original_overlap_m2=before,corrected_overlap_m2=after,triangles=len(floors[lod])))
assert len(changed)==5
assert not out.exists();shutil.copytree(source,out/'Wardale 5AT');dest=out/'Wardale 5AT/ccl_bundle';dest.write_bytes(next(iter(s.e.files.values())).save(packer=(67,65)))
e=UnityPy.load(str(dest));co={o.path_id:o for o in e.objects};assert set(co)==set(s.o)
for i,o in co.items():
 if i not in changed:assert hashlib.sha256(o.get_raw_data()).hexdigest()==s.before[i],i
 else:
  before=s.o[i].read_typetree();after=o.read_typetree();assert before.keys()==after.keys()
  # Export equals staged bytes; all data outside positions remains untouched.
  assert o.get_raw_data()==s.o[i].data
crc=0
for f in next(iter(e.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader')else f.bytes,crc)
sha=hashlib.sha256(dest.read_bytes()).hexdigest();receipt=json.loads((base/'candidate-receipt.json').read_text());receipt.update(candidate=str(dest),candidate_sha256=sha,candidate_crc=crc,baseline=str(source/'ccl_bundle'),baseline_sha256=PIN)
(out/'candidate-receipt.json').write_text(json.dumps(receipt,indent=2));snap=json.loads((base/'serialization-snapshot.json').read_text());snap['candidate_sha256']=sha;(out/'serialization-snapshot.json').write_text(json.dumps(snap,indent=2));shutil.copy2(base/'gpu-sample-points.json',out/'gpu-sample-points.json')
report=dict(status='geometry_checks_passed_native_visual_pending',candidate_sha256=sha,candidate_crc=crc,baseline_sha256=PIN,edits=edits,floor_overlap_checks=checks,changed_meshes=5,all_other_serialized_objects_byte_exact=True,all_textures_materials_behaviors_colliders_explosion_serialization_unchanged=True,AO='Existing Strong AO textures and UVs retained; floor overlap removed and seating face extended4mm; no new bake claimed')
(proof/'repair-receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

