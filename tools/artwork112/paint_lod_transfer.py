"""Transfer low LODs from their canonical new LOD0 paint field.

This prevents independently projecting a coarse LOD into a different old chart
or beyond a texture edge. Native geometry/normal records remain untouched.
"""
from pathlib import Path
import json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[2];P=R/'reference/cp112_part2'

def bary(point,vertices):
 a,b,c=vertices;e=b-a;f=c-a;d=point-a;g=np.array([[e@e,e@f],[e@f,f@f]]);ab=np.linalg.pinv(g,rcond=1e-12)@np.array([d@e,d@f]);w=np.maximum(np.r_[1-ab.sum(),ab],0);return w/max(w.sum(),1e-20)

def main():
 inv=json.loads((P/'paint-input.json').read_text());canon={};results=[]
 for kind in ['boiler','fairing']:
  row=next(r for r in inv['rows']if r['kind']==kind and r['name'].endswith('0'));d=np.load(row['file']);b=np.load(P/(str(row['mesh'])+'-projected.npz'));v=d['vertices'][b['sources']];tri=b['triangles'];charts=b['chart'];face_norm=d['normals'][d['triangles']].mean(1);trees={}
  for chart in np.unique(charts):
   indices=np.where(charts==chart)[0];trees[int(chart)]=(BVHTree.FromPolygons([Vector(x)for x in v],tri[indices].tolist(),all_triangles=True),indices)
  alltree=BVHTree.FromPolygons([Vector(x)for x in v],tri.tolist(),all_triangles=True);canon[kind]=(v,tri,b['uv0'],b['uv1'],charts,trees,alltree)
 for row in inv['rows']:
  if row['name'].endswith('0'):continue
  d=np.load(row['file']);verts=d['vertices'];tri=d['triangles'];v,ct,cu,cu1,charts,trees,alltree=canon[row['kind']];values={};assign=[];distances=[];newcharts=[]
  for t in tri:
   point=verts[t].mean(0);near,normal,index,distance=alltree.find_nearest(Vector(point));chart=int(charts[index]);tree,indices=trees[chart];newcharts.append(chart);keys=[]
   for old in t:
    near,normal,index,distance=tree.find_nearest(Vector(verts[old]));index=int(indices[index]);weights=bary(np.array(near),v[ct[index]]);key=(int(old),chart);values.setdefault(key,[]).append((weights@cu[ct[index]],weights@cu1[ct[index]]));keys.append(key);distances.append(distance)
   assign.append(keys)
  sources=list(range(len(verts)));uv=np.zeros((len(verts),2));uv1=np.zeros_like(uv);used=set();mapping={}
  for key,rows in values.items():
   old,chart=key
   if old not in used:index=old;used.add(old)
   else:index=len(sources);sources.append(old);uv=np.vstack([uv,np.zeros(2)]);uv1=np.vstack([uv1,np.zeros(2)])
   mapping[key]=index;uv[index]=np.mean([x[0]for x in rows],0);uv1[index]=np.mean([x[1]for x in rows],0)
  uv=uv.astype('f4');uv1=uv1.astype('f4');nt=np.array([[mapping[k]for k in keys]for keys in assign]);q=uv[nt].astype('f8');p=verts[tri];a=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)*.5;e=q[:,1]-q[:,0];f=q[:,2]-q[:,0];ua=np.abs(e[:,0]*f[:,1]-e[:,1]*f[:,0])*.5;bad=(ua<1e-14)&(a>1e-12)
  assert uv.min()>=0 and uv.max()<=1
  np.savez_compressed(P/(str(row['mesh'])+'-projected.npz'),sources=np.array(sources),triangles=nt,uv0=uv,uv1=uv1,chart=np.array(newcharts))
  result=dict(name=row['name'],seam_copies=len(sources)-len(verts),collapsed_triangles=int(bad.sum()),collapsed_area_m2=float(a[bad].sum()),atlas_bounds=[uv.min(0).tolist(),uv.max(0).tolist()],max_lod0_projection_distance_m=max(distances),density_rms_4k=float(np.sqrt(ua.sum()*4096**2/a.sum())),status='canonical_LOD0_transfer_pilot_requires_visual_review');results.append(result);print(json.dumps(result),flush=True)
 (P/'canonical-lod-transfer.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()
