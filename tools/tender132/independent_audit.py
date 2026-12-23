"""Independent exact-export tender support audit; no asset/native Editor writes."""
from pathlib import Path
import sys,json,hashlib,numpy as np
R=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(R/'tools/artwork112'),str(R/'tools/asset_reader')]
from paint_export import extract
from UnityPy.helpers.MeshHelper import MeshHandler
import UnityPy
P=R/'reference/cp132_tender'
stage=R/'build_out/tender132_candidate'
receipt=json.loads((stage/'candidate-receipt.json').read_text())
bundle=stage/'Wardale 5AT/ccl_bundle';baseline=Path(receipt['baseline'])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(bundle)==receipt['candidate_sha256']
e,o,t,tr,w,filters,_=extract(bundle)
be=UnityPy.load(str(baseline));bo={x.path_id:x for x in be.objects}
added=set(o)-set(bo);changed={i for i in bo if bo[i].get_raw_data()!=o[i].get_raw_data()}
assert added==set(receipt['added']) and changed==set(receipt['changed_existing'])
assert len(added)==17
assert all(bo[i].get_raw_data()==o[i].get_raw_data() for i in bo if bo[i].type.name in ('Material','Texture2D','MeshCollider','Shader'))
runtime='Wardale5ATPaints.dll';assert sha(bundle.parent/runtime)==sha(baseline.parent/runtime)
def path(go):
 a=[]
 while go:
  a.append(t(go).get('m_Name',''));tid=tr.get(go);parent=t(tid)['m_Father']['m_PathID'] if tid else 0
  go=t(parent)['m_GameObject']['m_PathID'] if parent else 0
 return '/'.join(reversed(a))
def geometry(mid,matrix):
 h=MeshHandler(o[mid].read());h.process();f=np.concatenate([np.asarray(f).reshape(-1,3) for f in h.get_triangles()]);v=np.asarray(h.m_Vertices);v=v@matrix[:3,:3].T+matrix[:3,3]
 assert np.isfinite(v[np.unique(f)]).all()
 return v,f,h
fixed=[];moving=[];mesh_cost=[]
for rid,x in o.items():
 if x.type.name!='MeshRenderer':continue
 d=t(rid);go=d['m_GameObject']['m_PathID'];p=path(go)
 if 'PROTO5AT_tender_template' not in p or go not in filters:continue
 is_fixed='5AT132 fixed saddle LOD' in p
 is_moving='/Bogie' in p and ('/Visual LOD' not in p) and (('/native_state_slot_' in p) or ('[5AT brakes]' in p))
 if not is_fixed and not is_moving:continue
 mid=filters[go][1];v,f,h=geometry(mid,w(tr[go]));tri=v[f]
 if is_fixed:
  lod=int(p[-1]);assert d['m_Materials']==[dict(m_FileID=0,m_PathID=5858763827115531117)]
  assert '/Bogie' not in p and '/5AT132 fixed tender body saddles/' in p
  ao=np.asarray(h.m_UV2);assert np.allclose(ao[np.unique(f)],[1,1,lod+1])
  fixed.append(dict(lod=lod,renderer=rid,mesh=mid,path=p,tri=tri))
  mesh_cost.append(dict(lod=lod,renderer=rid,mesh=mid,vertices=len(h.m_Vertices),triangles=len(f)))
 elif is_moving:moving.append(dict(path=p,tri=tri,pivot=2.6965 if '/BogieF/' in p else -2.6965))
assert len(fixed)==3
group=t(2185265067860698949)
for row in fixed:assert dict(renderer=dict(m_FileID=0,m_PathID=row['renderer'])) in group['m_LODs'][row['lod']]['renderers']
damage=t(4976741297468838917);groups=[];start=0
for n in damage['affectedGosLengths']:groups.append(damage['affectedGos'][start:start+n]);start+=n
assert start==len(damage['affectedGos'])==104
assert groups==[r['affectedGameObjects'] for r in damage['materialSwaps']]
assert damage['mats']==[r['swapMaterial'] for r in damage['materialSwaps']]
for row in fixed:
 go=t(row['renderer'])['m_GameObject']['m_PathID'];assert dict(m_FileID=0,m_PathID=go) in groups[2]

# Triangle/AABB broad phase with a true triangle SAT for any overlapping boxes.
# Exclude ONLY the intended central locating pins inside their bearing sockets.
fixed_tri=next(r['tri'] for r in fixed if r['lod']==0)
rad=np.sqrt(fixed_tri[:,:,0]**2+np.minimum(abs(fixed_tri[:,:,2]-2.6965),abs(fixed_tri[:,:,2]+2.6965))**2)
pin=np.all((rad<=.11001)&(fixed_tri[:,:,1]<=1.03001),axis=1)
fixed_tri=fixed_tri[~pin];flo=fixed_tri.min(1);fhi=fixed_tri.max(1)
def intersect(a,b):
 ea=np.roll(a,-1,axis=0)-a;eb=np.roll(b,-1,axis=0)-b;na=np.cross(ea[0],ea[1]);nb=np.cross(eb[0],eb[1])
 axes=[na,nb]+[np.cross(x,y) for x in ea for y in eb]+[np.cross(na,x) for x in ea]+[np.cross(nb,y) for y in eb]
 for axis in axes:
  length=np.linalg.norm(axis)
  if length<1e-12:continue
  axis/=length;pa=a@axis;pb=b@axis
  if min(pa.max(),pb.max())<max(pa.min(),pb.min())-1e-7:return False
 return True
clearance=[];hits=[]
for angle in [-10.,-5.,0.,5.,10.]:
 a=np.deg2rad(angle);rot=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
 broad=0;intersections=0;min_y_wheel=None;min_y_brake=None
 for row in moving:
  tri=row['tri'];pivot=np.array([0,0,row['pivot']]);q=(tri-pivot)@rot.T+pivot
  lo=q.min(1);hi=q.max(1)
  # Geometry entirely below supports has an exact vertical separation.
  if hi[:,1].max()<flo[:,1].min()-1e-7:continue
  for start in range(0,len(lo),256):
   overlap=np.all((hi[start:start+256,None,:]>=flo[None,:,:]-1e-7)&(lo[start:start+256,None,:]<=fhi[None,:,:]+1e-7),axis=2)
   rows,cols=np.where(overlap);broad+=len(rows)
   for j,k in zip(rows+start,cols):
    if intersect(q[j],fixed_tri[k]):
     intersections+=1;hits.append(dict(yaw_deg=angle,path=row['path'],moving_triangle=int(j),fixed_triangle=int(k)))
 clearance.append(dict(yaw_deg=angle,triangle_AABB_candidates=broad,actual_triangle_intersections=intersections))
delta=[]
for mid in sorted(changed):
 if o[mid].type.name!='Mesh':continue
 def nt(obj):
  h=MeshHandler(obj.read());h.process();return sum(np.asarray(a).size//3 for a in h.get_triangles())
 delta.append(dict(mesh=mid,before_triangles=nt(bo[mid]),after_triangles=nt(o[mid])))
images=[p.name for p in (P/'candidate-native').glob('*.png')]
result=dict(status='passed' if not hits else 'failed_geometry_intersection',candidate_sha256=sha(bundle),independent_scope_matches=True,new_objects=len(added),changed_existing=len(changed),materials_textures_shaders_colliders_byte_exact=True,runtime_byte_exact=True,fixed_meshes=mesh_cost,modified_bogie_triangle_cost=delta,net_triangle_delta_per_LOD={str(lod):sum((x['after_triangles']-x['before_triangles']) for x in delta if x['mesh'] in [r['mesh_id'] for r in json.loads((P/'current-structure.json').read_text()) if ('/Visual LOD2' in r['path'] if lod==2 else '/Visual LOD1' in r['path'] if lod==1 else '/Visual LOD' not in r['path'])])+next(x['triangles'] for x in mesh_cost if x['lod']==lod) for lod in range(3)},fixed_supports_registered_in_LODs=True,explosion_target_count=104,explosion_representations_agree=True,yaw_triangle_clearance=clearance,intended_pin_triangles_excluded=int(pin.sum()),hits=hits[:30],native_images_available=images,limits='Static neutral-yaw rig plus imposed +/-10degree yaw; native brake movement and continuous game track motion not simulated; intended locating-pin/socket overlap excluded only by explicit small radial/height mask.')
(P/'independent-review.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k not in ['native_images_available','modified_bogie_triangle_cost']},indent=2))
