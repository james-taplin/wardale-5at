"""Explicit front-panel mapping into the preserved Layout2 chart footprints.

Offline Blender helper. No original UV moves, nearest 3D projection, global
unwrap or packing. New roof, nose, sides and cavity faces have explicit maps.
The original chart's horizontal sections handle its central opening/steps.
"""
from pathlib import Path
import sys,json,math
import numpy as np
R=Path(__file__).resolve().parents[2];P=R/'reference/cp112_part2'
sys.path.insert(0,str(R/'tools/artwork106'))
import front_loft as loft

class Chart:
 def __init__(self,d,group,axes,labels):
  self.d=d;self.f=d['triangles'][labels[d['triangles'][:,0]]==group];self.p=d['vertices'][:,axes];p=self.p[self.f];self.a=p[:,0];self.inv=np.linalg.inv(np.stack([p[:,1]-p[:,0],p[:,2]-p[:,0]],axis=2));edges=np.sort(np.concatenate([self.f[:,[0,1]],self.f[:,[1,2]],self.f[:,[2,0]]]),axis=1);edges,count=np.unique(edges,axis=0,return_counts=True);self.outline=self.p[edges[count==1]];self.cache={};self.ambiguities=0
 def sections(self,z):
  key=round(float(z),7)
  if key not in self.cache:
   a,b=self.outline[:,0],self.outline[:,1];dz=b[:,1]-a[:,1];mask=(np.minimum(a[:,1],b[:,1])<=z)&(np.maximum(a[:,1],b[:,1])>z)&(abs(dz)>1e-12);a=a[mask];b=b[mask];values=np.sort(a[:,0]+(b[:,0]-a[:,0])*(z-a[:,1])/(b[:,1]-a[:,1]));values=np.unique(np.round(values,7));assert len(values)>=2 and len(values)%2==0,('Bad chart section',z,values.tolist());self.cache[key]=[(float(a),float(b))for a,b in values.reshape(-1,2)if b-a>1e-6]
  return self.cache[key]
 def sample(self,q):
  ab=np.einsum('nij,nj->ni',self.inv,np.asarray(q)-self.a);weights=np.c_[1-ab.sum(1),ab];hit=np.where(weights.min(1)>-1e-6)[0];assert len(hit),('Outside chart footprint',q,self.sections(q[1]))
  uv=weights[hit[0]]@self.d['uv0'][self.f[hit[0]],:2]
  if len(hit)>1:
   others=np.einsum('ni,nij->nj',weights[hit],self.d['uv0'][self.f[hit],:2]);assert abs(others-uv).max()<1e-4,('Ambiguous chart projection',q,others.tolist())
  return uv

def main():
 d=np.load(P/'fairing-donor.npz');v=d['vertices'];tri=d['triangles'];parent=np.arange(len(v))
 def root(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return int(i)
 for a,b,c in tri:
  for i,j in [(a,b),(b,c)]:
   i,j=root(i),root(j)
   if i!=j:parent[max(i,j)]=min(i,j)
 labels=np.array([root(i)for i in range(len(v))]);roof=Chart(d,637,[0,2],labels);sides={-1:Chart(d,0,[1,2],labels),1:Chart(d,1630,[1,2],labels)}
 print('SOURCE_SECTIONS',json.dumps({str(z):sides[-1].sections(z)for z in [5.9,6.,6.1,6.2,6.3,6.4,6.5,6.6,6.632]}),flush=True)
 def affine(group):
  ix=np.where(labels==group)[0];p=np.c_[v[ix,:2],np.ones(len(ix))];coef=np.linalg.lstsq(p,d['uv0'][ix,:2],rcond=None)[0];assert abs(p@coef-d['uv0'][ix,:2]).max()<1e-6;return coef
 yellow=affine(8938);blue=affine(8800);report=json.loads((P/'paint-input.json').read_text());rows=[]
 for row in report['rows']:
  if row['kind']!='fairing':continue
  data=np.load(row['file']);v=data['vertices'];faces=data['triangles'];uv=np.zeros((len(v),2));regions=[]
  for f in faces:
   points=v[f];center=points.mean(0);normal=np.cross(points[1]-points[0],points[2]-points[0]);params=[loft.parameters(loft.inverse(float(p[2])))for p in points];onroof=all(abs(p[1]-loft.height(float(p[0]),float(p[2])))<.0006 for p in points);front=abs(points[:,2]-loft.FRONT).max()<2e-5;back=abs(points[:,2]-5.9).max()<2e-5;side=all(abs(abs(p[0])-a[2])<.0006 and p[1]<=a[1]-a[3]+.0006 for p,a in zip(points,params))
   side=side and abs(normal[0])>np.linalg.norm(normal)*.5
   if front or onroof and points[:,1].max()<=1.70001 and abs(normal[2])>=max(abs(normal[0]),abs(normal[1])):
    region='nose';values=[]
    for x,y,z in points:
     # The cap is already within the original yellow panel. On its swept
     # continuation, fit between the original well edge and rounded outside.
     if front:sx=x
     else:
      inside=.39+(y-1.57)*(.24/.45)if y>1.57 else 0.;outside=.94 if y<1.448 else .94-.25*min(1,(y-1.448)/.252);hw=loft.parameters(loft.inverse(float(z)))[2];sx=np.sign(x)*(inside+(abs(x)-inside)*(outside-inside)/max(hw-inside,.01))
     values.append(np.array([sx,y,1.])@yellow)
   elif onroof and not back:
    region='roof';values=[]
    for x,y,z in points:
     sz=5.9+(z-5.9)*(.84799/.854);intervals=roof.sections(float(sz));sideSign=-1 if x<0 else 1;segment=next((a for a in intervals if a[0]-1e-5<=x<=a[1]+1e-5),None)
     if segment is None:segment=intervals[0]if sideSign<0 else intervals[-1]
     a,b=segment;_,top,hw,r=loft.parameters(loft.inverse(float(z)));inside=.39+(top-1.57)*(.24/.45)if z>=6.122-1e-6 and 1.57<top<2.02 else 0.
     if len(intervals)>1:sourceInner=min(abs(a),abs(b));sourceOuter=max(abs(a),abs(b));sx=sideSign*(sourceInner+(abs(x)-inside)*(sourceOuter-sourceInner)/max(hw-inside,.01))
     else:sx=x*(b-a)/(2*hw)+(a+b)/2
     # Numerical interior inset only; existing source-chart dilation supplies
     # the actual mip padding. No global UV clamping or footprint repair.
     assert a-2e-4<=sx<=b+2e-4,('Unexpected roof normalization',x,y,z,sx,a,b);sx=max(a+1e-5,min(b-1e-5,sx));values.append(roof.sample([sx,sz]))
   elif side and not back:
    region='side';values=[];chart=sides[-1 if center[0]<0 else 1]
    for x,y,z in points:
     sz=5.90001+(z-5.9)*(.732/.854);segments=chart.sections(float(sz));low,high=segments[-1];low=max(low,1.2);assert high>low;_,top,hw,r=loft.parameters(loft.inverse(float(z)));sy=low+(y-1.2)*(high-low)/max(top-r-1.2,.01);assert low-2e-4<=sy<=high+2e-4;sy=max(low+1e-5,min(high-1e-5,sy));values.append(chart.sample([sy,sz]))
   else:
    region='cavity';axis=int(np.argmax(abs(normal)));axes=[i for i in range(3)if i!=axis];q=points[:,axes];ranges=np.array([[-1.30,1.30],[1.2,2.25],[5.9,6.76]])[axes];q=(q-ranges[:,0])/(ranges[:,1]-ranges[:,0]);xy=np.c_[(q[:,0]-.5)*1.50,1.24+q[:,1]*.25,np.ones(3)];values=xy@blue
   uv[f]=values;regions.append(region)
  uv=uv.astype('f4');q=uv[faces].astype('f8');p=v[faces];area=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)/2;a=q[:,1]-q[:,0];b=q[:,2]-q[:,0];ua=abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])/2;density=np.sqrt(np.divide(ua*4096**2,area,out=np.zeros_like(area),where=area>1e-18));bad=(ua<1e-14)&(area>1e-12)
  assert np.isfinite(uv).all()and uv.min()>=0 and uv.max()<=1
  assert not bad.any(),('Nondegenerate surface lost UV area',row['name'],int(bad.sum()),float(area[bad].sum()))
  stats=[]
  for name in sorted(set(regions)):
   mask=np.array(regions)==name;order=np.argsort(density[mask]);aa=area[mask][order];percentiles=np.interp([.05,.5,.95],np.cumsum(aa)/aa.sum(),density[mask][order]);stats.append(dict(region=name,area_m2=float(aa.sum()),density_4k_p05_p50_p95=percentiles.tolist(),collapsed_area_m2=float(area[mask&bad].sum())))
  result=dict(name=row['name'],mesh=row['mesh'],regions=stats,collapsed_triangles=int(bad.sum()),collapsed_area_m2=float(area[bad].sum()),status='front_explicit_mapping_requires_native_and_density_review');rows.append(result)
  np.savez_compressed(P/(str(row['mesh'])+'-front-param.npz'),sources=np.arange(len(v)),triangles=faces,uv0=uv,uv1=np.zeros_like(uv),region=np.array(regions));print(json.dumps(result),flush=True)
 (P/'front-param-report.json').write_text(json.dumps(dict(status='pilot_only',rows=rows),indent=2)+'\n')

if __name__=='__main__':main()
