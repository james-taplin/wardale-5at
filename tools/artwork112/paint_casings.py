"""Deterministic casing paint coordinates in the locked boiler-top chart.

Uses the casing's known heightfield parameters and interpolation INSIDE the
original chart's theta/z triangles. No nearest 3D neighbour or extrapolation.
Only new casing meshes; original Layout2 and all map files stay untouched.
Run with Blender's bundled mathutils/numpy, no new project dependency.
"""
from pathlib import Path
import json,math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[2];P=R/'reference/cp112_part2'

def main():
 report=json.loads((P/'paint-input.json').read_text());donor=np.load(P/'boiler-donor.npz');v=donor['vertices'];tri=donor['triangles'];parent=np.arange(len(v))
 def root(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return int(i)
 for a,b,c in tri:
  for i,j in [(a,b),(b,c)]:
   i,j=root(i),root(j)
   if i!=j:parent[max(i,j)]=min(i,j)
 source=tri[np.array([root(t[0])==0 for t in tri])]
 theta=np.arctan2(v[:,0],v[:,1]-2.617);param=np.c_[theta,v[:,2],np.zeros(len(v))]
 edges=np.sort(np.concatenate([source[:,[0,1]],source[:,[1,2]],source[:,[2,0]]]),axis=1);edges,counts=np.unique(edges,axis=0,return_counts=True);boundary=edges[counts==1];outline=param[boundary,:2];sections={}
 def section(z):
  key=round(z,7)
  if key not in sections:
   a=outline[:,0];b=outline[:,1];mask=(np.minimum(a[:,1],b[:,1])<=z+1e-8)&(np.maximum(a[:,1],b[:,1])>=z-1e-8)&(np.abs(b[:,1]-a[:,1])>1e-9)
   a=a[mask];b=b[mask];q=a[:,0]+(b[:,0]-a[:,0])*(z-a[:,1])/(b[:,1]-a[:,1]);assert len(q)>=2
   sections[key]=(float(q.min()),float(q.max()))
  return sections[key]
 tree=BVHTree.FromPolygons([Vector(p)for p in param],source.tolist(),all_triangles=True)
 result=[]
 for row in report['rows']:
  if row['kind']!='boiler':continue
  d=np.load(row['file']);vertices=d['vertices'];faces=d['triangles'];uv=[];uv1=[];maxmiss=0.;minimum=1.
  for x,y,z in vertices:
   side=1 if x>0 else -1;t=max(0,min(1,(z-1.760)/2.510));e=1.
   if t<.12:e=math.sqrt(max(0,1-((.12-t)/.12)**2))
   elif t>.85:e=math.sqrt(max(0,1-((t-.85)/.15)**2))
   e=max(.01,e);u=(x-side*.430)/(.290*e)
   # Each casing reuses the complete, clean boiler-top width, at the same
   # longitudinal station. This provides useful density over the bulged roof
   # without sampling side lettering/bands. Paint symmetry is intentional;
   # separate markings on the two casings require a future atlas revision.
   low,high=section(z);target=Vector(((low+high)*.5+u*e*(high-low)*.45,z,0))
   hit,n,index,miss=tree.find_nearest(target);assert index is not None
   # Blender's float32 nearest-point arithmetic on long, thin parameter
   # triangles incurs ~1e-5 error. Exact barycentric containment below is the
   # authoritative footprint test; this is only a coarse plane/hull guard.
   assert miss<1e-4,('Outside verified boiler chart',row['name'],tuple(target),miss)
   f=source[index];a,b,c=param[f,:2];q=np.array(target[:2]);ab=np.linalg.solve(np.stack([b-a,c-a],axis=1),q-a);weights=np.array([1-ab.sum(),*ab]);minimum=min(minimum,float(weights.min()));maxmiss=max(maxmiss,miss)
   assert weights.min()>-2e-5,'Unbounded atlas extrapolation'
   uv.append(weights@donor['uv0'][f,:2]);uv1.append(weights@donor['uv1'][f,:2] if donor['uv1'].shape[1]>=2 else np.zeros(2))
  uv=np.asarray(uv,dtype='f4');uv1=np.asarray(uv1,dtype='f4');q=uv[faces].astype('f8');points=vertices[faces];area=np.linalg.norm(np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0]),axis=1)*.5
  a=q[:,1]-q[:,0];b=q[:,2]-q[:,0];ua=np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])*.5;density=np.sqrt(np.divide(ua*4096**2,area,out=np.zeros_like(area),where=area>1e-16));collapsed=(ua<1e-14)&(area>1e-12)
  assert np.isfinite(uv).all()and uv.min()>=0 and uv.max()<=1
  assert not collapsed.any(),('Collapsed casing chart',row['name'],int(collapsed.sum()),float(area[collapsed].sum()))
  order=np.argsort(density);cum=np.cumsum(area[order])/area.sum();pct=np.interp([.05,.5,.95],cum,density[order]);visible=density[area>1e-8]
  file=P/(str(row['mesh'])+'-casing-param.npz');np.savez_compressed(file,sources=np.arange(len(vertices)),triangles=faces,uv0=uv,uv1=uv1,chart=np.zeros(len(faces),dtype=int))
  outline_uv=donor['uv0'][boundary,:2];a=outline_uv[:,0];edge=outline_uv[:,1]-a;length=np.sum(edge*edge,axis=1);padding=1.
  for q in uv:
   ratio=np.clip(np.sum((q-a)*edge,axis=1)/np.maximum(length,1e-20),0,1);distance=np.linalg.norm(q-(a+ratio[:,None]*edge),axis=1).min();padding=min(padding,float(distance))
  stats=dict(name=row['name'],mesh=row['mesh'],file=str(file),world_area_m2=float(area.sum()),area_weighted_density_4k_p05_p50_p95=pct.tolist(),area_weighted_density_2k_p05_p50_p95=(pct/2).tolist(),rms_density_4k=float(math.sqrt(ua.sum()*4096**2/area.sum())),collapsed_area_m2=float(area[collapsed].sum()),min_atlas_border_margin_px_4k=padding*4096,min_atlas_border_margin_px_2k=padding*2048,max_parameter_miss=maxmiss,min_barycentric_weight=minimum,uv_bounds=[uv.min(0).tolist(),uv.max(0).tolist()],unchanged_original_maps=True,overlap='Paint only: corresponding boiler-top cladding is reused; AO remains an independent channel requiring separate later authoring.')
  result.append(stats);print(json.dumps(stats),flush=True)
 (P/'casing-param-report.json').write_text(json.dumps(dict(status='explicit_casing_UV_pilot_requires_native_visual_review',rows=result),indent=2)+'\n')

if __name__=='__main__':main()
