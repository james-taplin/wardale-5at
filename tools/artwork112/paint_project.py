"""Blender offline projection pilot onto the existing locked paint atlas.

No unwrap/repack of any original surface. Projection boundaries duplicate only
new-geometry vertex records; mapped charts/coverage must be reviewed separately.
"""
from pathlib import Path
import json,sys,math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[2];P=R/'reference/cp112_part2'

def main():
 report=json.loads((P/'paint-input.json').read_text());donors={}
 for row in report['donors']:
  d=np.load(row['file']);v=d['vertices'];tri=d['triangles'];uv=d['uv0'][:,:2]
  # Components retain original seam-separated charts. No mirrored world-space
  # parts are merged simply because their paint coordinates happen to overlap.
  parents=np.arange(len(v))
  def find(i):
   while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
   return int(i)
  for a,b,c in tri:
   for i,j in [(a,b),(b,c)]:
    i,j=find(int(i)),find(int(j))
    if i!=j:parents[max(i,j)]=min(i,j)
  groups=np.array([find(int(t[0]))for t in tri]);points=v[tri];u=points[:,1]-points[:,0];w=points[:,2]-points[:,0]
  gram=np.stack([np.stack([np.einsum('ij,ij->i',u,u),np.einsum('ij,ij->i',u,w)],1),np.stack([np.einsum('ij,ij->i',u,w),np.einsum('ij,ij->i',w,w)],1)],1)
  inverse=np.linalg.pinv(gram,rcond=1e-12);fn=np.cross(u,w);fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-20);trees={}
  for axis in range(3):
   for sign in [-1,1]:
    mask=fn[:,axis]*sign>.35
    if row['kind']=='boiler':mask&=points.mean(1)[:,2]<6.0
    ix=np.where(mask)[0];assert len(ix)
    trees[(axis,sign)]=(BVHTree.FromPolygons([Vector(x)for x in v],tri[ix].tolist(),all_triangles=True),ix)
  donors[row['kind']]=(d,trees,groups,inverse,u,w)
 results=[]
 for row in report['rows']:
  d=np.load(row['file']);v=d['vertices'];tri=d['triangles'];donor,trees,groups,inverse,u,w=donors[row['kind']];dv=donor['vertices'];dt=donor['triangles'];du=donor['uv0'][:,:2];du1=donor['uv1'][:,:2]
  uses={};assignments=[];distances=[];face_charts=[];position_uses={}
  for face,t in enumerate(tri):
   point=v[t].mean(0);face_normal=d['normals'][t].mean(0);axis=int(np.argmax(np.abs(face_normal)));sign=1 if face_normal[axis]>=0 else -1;bvh,indices=trees[(axis,sign)];near,normal,local_index,distance=bvh.find_nearest(Vector(point));assert local_index is not None;index=int(indices[local_index])
   distances.append(distance);chart=int(groups[index]);face_charts.append(chart);assignment=[]
   for old in t:
    delta=v[old]-dv[dt[index,0]];ab=inverse[index]@np.array([np.dot(delta,u[index]),np.dot(delta,w[index])]);weights=np.array([1-ab.sum(),ab[0],ab[1]])
    uv=weights@du[dt[index]];uv1=weights@du1[dt[index]]if du1.size else np.zeros(2)
    key=(int(old),chart);uses.setdefault(key,[]).append((uv,uv1));assignment.append(key)
    position_key=tuple(np.round(v[old],5))+(chart,);position_uses.setdefault(position_key,[]).append((uv,uv1))
   assignments.append(assignment)
  sources=list(range(len(v)));uv=np.zeros((len(v),2));uv1=np.zeros((len(v),2));mapping={};claimed=set()
  for key,values in uses.items():
   old,chart=key
   if old not in claimed:index=old;claimed.add(old)
   else:index=len(sources);sources.append(old);uv=np.vstack([uv,np.zeros(2)]);uv1=np.vstack([uv1,np.zeros(2)])
   values=position_uses[tuple(np.round(v[old],5))+(chart,)]
   mapping[key]=index;uv[index]=np.mean([x[0]for x in values],0);uv1[index]=np.mean([x[1]for x in values],0)
  uv=uv.astype('f4');uv1=uv1.astype('f4')
  nt=np.array([[mapping[k]for k in a]for a in assignments]);sources=np.array(sources);xy=uv[nt].astype('f8');world=v[tri]
  area=np.linalg.norm(np.cross(world[:,1]-world[:,0],world[:,2]-world[:,0]),axis=1)*.5
  delta1=xy[:,1]-xy[:,0];delta2=xy[:,2]-xy[:,0];ua=np.abs(delta1[:,0]*delta2[:,1]-delta1[:,1]*delta2[:,0])*.5
  density=np.sqrt(np.divide(ua*4096**2,area,out=np.zeros_like(area),where=area>1e-14));collapsed=(ua<1e-14)&(area>1e-12);outside=((uv<0)|(uv>1)).any(1)
  file=P/(str(row['mesh'])+'-projected.npz');np.savez_compressed(file,sources=sources,triangles=nt,uv0=uv,uv1=uv1,chart=np.array(face_charts))
  result=dict(name=row['name'],mesh=row['mesh'],file=str(file),seam_copies=len(sources)-len(v),world_area_m2=float(area.sum()),collapsed_area_m2=float(area[collapsed].sum()),collapsed_triangles=int(collapsed.sum()),outside_atlas_vertices=int(outside.sum()),density_px_per_m_4k_area_weighted_rms=float(np.sqrt((ua.sum()*4096**2)/area.sum())),density_percentiles_4k=np.percentile(density[area>1e-10],[0,5,50,95,100]).tolist(),max_transfer_distance_m=max(distances),status='projection_pilot_requires_chart_footprint_and_native_visual_review')
  results.append(result);print(json.dumps(result),flush=True)
 (P/'projection-pilot.json').write_text(json.dumps(dict(status='pilot_not_paint_ready',rows=results),indent=2)+'\n')

if __name__=='__main__':main()
