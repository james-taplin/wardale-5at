"""Fit two restrained polymer deck caps to the actual frozen122 surfaces.

The ordinary Python pass reads native CCL meshes. A hidden background Blender
pass clips their real upper triangles, extrudes8mm and bevels only the upper
perimeter2mm. No Unity, texture, shader, collider or installed-file changes.
"""
from pathlib import Path
import sys,json,math,hashlib,subprocess,os
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'reference/cp124_front_finish/tread_caps.json'
SOURCE=ROOT/'build_out/artwork122_dark_reflectors/Wardale 5AT/ccl_bundle'
PIN='872df17d1e3b63ec2281c5c3393a9623ae66974f505e9f95e1893ae88b44f95b'
BLENDER=Path(r'B:\SteamLibrary\steamapps\common\Blender\blender.exe')
IDS=[-5013787014341487435,3359462976904222666,-5489603431736333554]
X0,X1,Z0,Z1,RADIUS=.700,1.120,5.940,6.350,.025
GAP,THICKNESS,BEVEL=.0003,.008,.002

def tangent_basis(vertices,normals):
 result_n=[];result_t=[]
 for p,n in zip(vertices,normals):
  length=math.sqrt(sum(a*a for a in n));n=[a/length for a in n];axis=[-1. if p[0]<0 else 1.,0.,0.];dot=sum(a*b for a,b in zip(axis,n));u=[a-dot*b for a,b in zip(axis,n)];length=math.sqrt(sum(a*a for a in u))
  if length<1e-8:
   axis=[0.,0.,1.];dot=sum(a*b for a,b in zip(axis,n));u=[a-dot*b for a,b in zip(axis,n)];length=math.sqrt(sum(a*a for a in u))
  u=[a/length for a in u];w=1 if n[0]*u[1]-n[1]*u[0]>=0 else -1;result_n.append(n);result_t.append([*u,w])
 return result_n,result_t

def native_input():
 import numpy as np
 sys.path.insert(0,str(ROOT/'tools/asset_reader'))
 import UnityPy
 from UnityPy.helpers.MeshHelper import MeshHandler
 assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==PIN
 env=UnityPy.load(str(SOURCE));objects={o.path_id:o for o in env.objects}
 trees={};trs={};names={}
 for i,o in objects.items():
  if o.type.name in ['Transform','GameObject','MeshFilter']:
   trees[i]=o.read_typetree()
   if o.type.name=='Transform':trs[trees[i]['m_GameObject']['m_PathID']]=i
   elif o.type.name=='GameObject':names[i]=trees[i]['m_Name']
 cache={}
 def world(tid):
  if tid in cache:return cache[tid]
  t=trees[tid];q=t['m_LocalRotation'];x,y,z,w=[q[k]for k in 'xyzw'];rot=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
  m=np.eye(4);m[:3,:3]=rot@np.diag([t['m_LocalScale'][k]for k in 'xyz']);m[:3,3]=[t['m_LocalPosition'][k]for k in 'xyz'];parent=t['m_Father']['m_PathID'];cache[tid]=world(parent)@m if parent else m;return cache[tid]
 rootgo=next(i for i,n in names.items()if n=='PROTO5AT_template');inv=np.linalg.inv(world(trs[rootgo]))
 def path(go):
  out=[];tid=trs[go]
  while tid:
   t=trees[tid];out.append(names[t['m_GameObject']['m_PathID']]);tid=t['m_Father']['m_PathID']
  return '/'.join(reversed(out))
 def read(mid,matrix):
  h=MeshHandler(objects[mid].read());h.process();v=np.asarray(h.m_Vertices)[:,:3]@matrix[:3,:3].T+matrix[:3,3];n=np.asarray(h.m_Normals)[:,:3]@np.linalg.inv(matrix[:3,:3])if h.m_Normals else np.zeros_like(v);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-30);tri=np.concatenate([np.asarray(t).reshape(-1,3)for t in h.get_triangles()]);return dict(vertices=v.tolist(),normals=n.tolist(),triangles=tri.tolist())
 receivers=[];obstacles=[]
 for mid in IDS:
  mf=next(t for i,t in trees.items()if objects[i].type.name=='MeshFilter'and t['m_Mesh']['m_PathID']==mid);matrix=inv@world(trs[mf['m_GameObject']['m_PathID']]);receivers.append(dict(lod=IDS.index(mid),source_mesh=mid,root_matrix=matrix.tolist(),**read(mid,matrix)))
 seen=set()
 for i,t in trees.items():
  if objects[i].type.name!='MeshFilter':continue
  go=t['m_GameObject']['m_PathID'];p=path(go);mid=t['m_Mesh']['m_PathID']
  if not mid or mid not in objects or objects[mid].type.name!='Mesh':continue
  if 'smoke_deflectors/'not in p and '/Model/5AT/engine/lamp_F_head_'not in p and '/Model/5AT/engine/lamp_F_marker_'not in p:continue
  matrix=inv@world(trs[go]);instance=(mid,tuple(np.round(matrix.ravel(),7)))
  if instance in seen:continue
  seen.add(instance);obstacles.append(dict(name=p,**read(mid,matrix)))
 OUT.parent.mkdir(parents=True,exist_ok=True)
 OUT.write_text(json.dumps(dict(status='native_input_pending_cap_export',source=str(SOURCE),source_sha256=PIN,receivers=receivers,obstacles=obstacles),separators=(',',':')))
 flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
 result=subprocess.run([str(BLENDER),'--background','--factory-startup','--python',str(Path(__file__).resolve()),'--','--blender'],capture_output=True,text=True,creationflags=flags)
 print(result.stdout);print(result.stderr);assert result.returncode==0
 data=json.loads(OUT.read_text());assert data['status']=='fitted_caps_exported_requires_native_visual_review';print(OUT)

def blender_export():
 import bpy,bmesh
 from mathutils import Vector
 from mathutils.bvhtree import BVHTree
 bpy.ops.wm.read_factory_settings(use_empty=True)
 data=json.loads(OUT.read_text());original=data
 def tree(row):return BVHTree.FromPolygons([Vector(p)for p in row['vertices']],row['triangles'],all_triangles=True)
 obstacles=[(row['name'],tree(row))for row in data['obstacles']]
 lods=[]
 for receiver in data['receivers']:
  lod=receiver['lod'];points=[Vector(p)for p in receiver['vertices']];normals=[Vector(n)for n in receiver['normals']];surface=tree(receiver)
  arc=5 if lod==0 else 4 if lod==1 else 3;outline=[]
  for cx,cz,start in [(X1-RADIUS,Z0+RADIUS,-90),(X1-RADIUS,Z1-RADIUS,0),(X0+RADIUS,Z1-RADIUS,90),(X0+RADIUS,Z0+RADIUS,180)]:
   for j in range(arc+1):
    a=math.radians(start+90*j/arc);outline.append((cx+RADIUS*math.cos(a),cz+RADIUS*math.sin(a)))
  combined_v=[];combined_n=[];combined_tri=[];side_proof=[];all_bottom=[]
  for side in (-1,1):
   vertices=[];native_n=[];faces=[];weld={};sample_gaps=[]
   def clip(poly,a,b):
    result=[]
    def distance(q):u,z=side*q[0].x,q[0].z;return(b[0]-a[0])*(z-a[1])-(b[1]-a[1])*(u-a[0])
    for p,q in zip(poly,poly[1:]+poly[:1]):
     dp,dq=distance(p),distance(q);ip,iq=dp>=-1e-10,dq>=-1e-10
     if ip:result.append(p)
     if ip!=iq:
      t=dp/(dp-dq);result.append((p[0].lerp(q[0],t),p[1].lerp(q[1],t)))
    return result
   def add(p,n):
    n=n.normalized();p=p+n*GAP;key=tuple(round(x,7)for x in p)
    # Shared clipping intersections computed in opposite edge directions can
    # differ by a float32 ULP. Weld within2microns, far below the fit allowance.
    for i,old in enumerate(vertices):
     if (old-p).length_squared<=.000002**2:return i
    if key not in weld:weld[key]=len(vertices);vertices.append(p);native_n.append(n)
    return weld[key]
   selected=0
   for tri in receiver['triangles']:
    p=[points[i]for i in tri];gn=(p[1]-p[0]).cross(p[2]-p[0])
    if gn.y<=.05*gn.length:continue
    if max(side*q.x for q in p)<X0 or min(side*q.x for q in p)>X1 or max(q.z for q in p)<Z0 or min(q.z for q in p)>Z1:continue
    poly=[(points[i].copy(),normals[i].copy())for i in tri]
    for a,b in zip(outline,outline[1:]+outline[:1]):
     poly=clip(poly,a,b)
     if len(poly)<3:break
    if len(poly)<3:continue
    centre=sum((q[0]for q in poly),Vector())/len(poly);hit,_,_,_=surface.ray_cast(Vector((centre.x,6,centre.z)),Vector((0,-1,0)),10)
    if hit is None or abs(hit.y-centre.y)>.00005:continue # excludes hidden lamp bores/caps
    indices=[add(p,n)for p,n in poly]
    for j in range(1,len(indices)-1):
     f=[indices[0],indices[j],indices[j+1]]
     if (vertices[f[1]]-vertices[f[0]]).cross(vertices[f[2]]-vertices[f[0]]).length_squared<1e-20:continue
     if (vertices[f[1]]-vertices[f[0]]).cross(vertices[f[2]]-vertices[f[0]]).y<0:f.reverse()
     faces.append(tuple(f))
    selected+=1
   count=len(vertices);assert count>12 and faces,(lod,side,'empty receiver')
   edges={}
   for f in faces:
    for a,b in zip(f,f[1:]+f[:1]):edges.setdefault(tuple(sorted((a,b))),[]).append((a,b))
   boundary=[owners[0]for owners in edges.values()if len(owners)==1];assert max(map(len,edges.values()))==2
   # The underside consists of actual native triangles; sample its centres
   # and vertices against the native receiver rather than analytic height.
   for f in faces:
    for weights in [(1,0,0),(0,1,0),(0,0,1),(1/3,1/3,1/3),(.6,.2,.2),(.2,.6,.2),(.2,.2,.6)]:
     p=sum((vertices[i]*w for i,w in zip(f,weights)),Vector());hit,_,_,_=surface.ray_cast(Vector((p.x,6,p.z)),Vector((0,-1,0)),10);assert hit is not None;sample_gaps.append(p.y-hit.y)
   assert min(sample_gaps)>-.00001 and max(sample_gaps)<=.0005,(lod,side,'base gap',min(sample_gaps),max(sample_gaps))
   all_bottom.extend(vertices)
   vertices += [p+n*THICKNESS for p,n in zip(vertices,native_n)]
   volume_faces=[tuple(reversed(f))for f in faces]+[tuple(i+count for i in f)for f in faces]+[(a,b,b+count,a+count)for a,b in boundary]
   mesh=bpy.data.meshes.new('Fitted polymer cap');mesh.from_pydata(vertices,[],volume_faces);mesh.update();bm=bmesh.new();bm.from_mesh(mesh);bm.verts.ensure_lookup_table();bm.edges.ensure_lookup_table();topkeys={tuple(sorted((a+count,b+count)))for a,b in boundary};topedges=[e for e in bm.edges if tuple(sorted(v.index for v in e.verts))in topkeys]
   print('CAP_PRE_BEVEL',lod,side,'vertices',count,'faces',len(faces),'nonmanifold',sum(not e.is_manifold for e in bm.edges))
   assert all(e.is_manifold for e in bm.edges),(lod,side,'base extrusion not manifold')
   assert topedges
   bmesh.ops.bevel(bm,geom=topedges,offset=BEVEL,offset_type='OFFSET',segments=2,profile=.5,affect='EDGES',clamp_overlap=True)
   bmesh.ops.triangulate(bm,faces=list(bm.faces));bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));assert all(e.is_manifold for e in bm.edges),(lod,side,'not manifold');bm.to_mesh(mesh);bm.free();mesh.update()
   cap_tree=BVHTree.FromPolygons([v.co.copy()for v in mesh.vertices],[list(p.vertices)for p in mesh.polygons],all_triangles=True);clear=[]
   samples=[v.co.copy()for v in mesh.vertices]+[p.center.copy()for p in mesh.polygons]
   for name,obstacle in obstacles:
    intersections=cap_tree.overlap(obstacle);assert not intersections,(lod,side,'obstacle overlap',name,len(intersections));distance=min((obstacle.find_nearest(p)[3]for p in samples),default=None);clear.append(dict(obstacle=name,sampled_min_distance_m=distance,no_BVH_triangle_overlap=True))
   offset=len(combined_v)
   for v in mesh.vertices:combined_v.append(list(v.co));combined_n.append(list(v.normal.normalized()))
   for p in mesh.polygons:
    assert len(p.vertices)==3;combined_tri.append([offset+i for i in p.vertices])
   side_proof.append(dict(side=side,receiver_triangles_clipped=selected,base_vertices=count,underside_samples=len(sample_gaps),underside_vertical_gap_min_m=min(sample_gaps),underside_vertical_gap_max_m=max(sample_gaps),closed_manifold=True,beveled_top_edges=len(topedges),clearance=clear))
  uv=[];combined_n,tangents=tangent_basis(combined_v,combined_n)
  for p in combined_v:uv.append([(abs(p[0])-(X0-.010))/(X1-X0+.020),(p[2]-(Z0-.010))/(Z1-Z0+.020)])
  finite=all(math.isfinite(x)for rows in [combined_v,combined_n,uv,tangents]for row in rows for x in row);assert finite
  orthogonality=max(abs(sum(a*b for a,b in zip(n,t)))for n,t in zip(combined_n,tangents));assert orthogonality<1e-10
  proof=dict(all_attributes_finite=finite,max_abs_tangent_normal_dot=orthogonality,minimum_abs_x_m=min(abs(p[0])for p in combined_v),central_well_max_abs_x_bound_m=.630,central_well_axis_clearance_m=min(abs(p[0])for p in combined_v)-.630,upper_step_opening_y_max_bound_m=1.510,upper_step_axis_clearance_m=min(p[1]for p in combined_v)-1.510,geometry_untouched_by_tangent_normalization=True)
  lods.append(dict(lod=lod,name='Artwork124_black_tread_caps_LOD'+str(lod),vertices=combined_v,normals=combined_n,uv0=uv,tangents=tangents,triangles=combined_tri,proof=side_proof,additional_proof=proof))
 final=dict(status='fitted_caps_exported_requires_native_visual_review',source=original['source'],source_sha256=original['source_sha256'],footprint=dict(abs_x=[X0,X1],z=[Z0,Z1],corner_radius_m=RADIUS),base_normal_gap_m=GAP,nominal_core_thickness_m=THICKNESS,top_edge_bevel_m=BEVEL,bevel_segments=2,material_contract='Existing black polymer material selected by root; no new textures/shader required',clearance_scope='No BVH triangle overlap with actual frozen native deflector/lens meshes; sampled nearest distances, not continuous distance proof. Receiver underside gap sampled within each clipped native triangle. Front/cab/control geometry untouched.',lods=lods)
 OUT.write_text(json.dumps(final,separators=(',',':')))
 print('TREAD_CAP_EXPORT',[(l['lod'],len(l['vertices']),len(l['triangles']))for l in lods])

if __name__=='__main__':
 if '--blender'in sys.argv:blender_export()
 else:native_input()
