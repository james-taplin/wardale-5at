"""Read-only clearance samples of exported casing service covers/footplates."""
from pathlib import Path
import numpy as np,json
from paint_export import extract
R=Path(__file__).resolve().parents[2];P=R/'reference/cp112_part2'
e,o,t,tr,w,filters,mesh=extract(R/'build_out/artwork112_casing_param_v2/Wardale 5AT/ccl_bundle')
found=[(g,m)for g,(_,m)in filters.items()if m in o and t(m)['m_Name']=='Artwork106_heater_hardware_LOD0'];assert len(found)==1,len(found)
go,mid=found[0];hw=mesh(mid,w(tr[go]));np.savez_compressed(P/'hardware-lod0.npz',**hw)
d=np.load(P/'6965890871779307764-paint.npz');points=d['vertices'][d['triangles']];q=points[:,:,[0,2]];a=q[:,0];inv=np.linalg.inv(np.stack([q[:,1]-a,q[:,2]-a],axis=2))
def gap(p):
 ab=np.einsum('nij,nj->ni',inv,p[[0,2]]-a);weights=np.c_[1-ab.sum(1),ab];mask=weights.min(1)>-1e-7
 return float(p[1]-(weights[mask]*points[mask,:,1]).sum(1).max())if mask.any()else None
rows=[];p=hw['vertices'][hw['triangles']]
def check(label,mask):
 selected=p[mask];gaps=[]
 for f in selected:
  for i in range(1,10):
   for j in range(1,10-i):
    g=gap(f[0]*(1-(i+j)/10)+f[1]*i/10+f[2]*j/10)
    if g is not None:gaps.append(g)
 rows.append(dict(feature=label,triangles=len(selected),samples=len(gaps),min_vertical_clearance_mm=min(gaps)*1000 if gaps else None,max_vertical_clearance_mm=max(gaps)*1000 if gaps else None,buried_samples=sum(g<0 for g in gaps)))
for side in [-1,1]:
 dist=np.linalg.norm(p[:,:,[0,2]]-[side*.530,3.98],axis=2);check('service cover '+str(side),(dist.max(1)<.071)&(dist.min(1)<.004))
 for z in [2.2,3.8]:
  for offset in [-.285,.285]:
   x=side*.43+offset;check('saddle region '+str((side,z,offset)),(abs(p[:,:,0]-x).max(1)<.0381)&(abs(p[:,:,2]-z).max(1)<.0321))
(P/'fitting-clearances.json').write_text(json.dumps(dict(hardware_mesh=mid,scope='Exported LOD0 triangle samples, vertical distances, saddle selection includes plate and captive foot, not all fitting acceptance',rows=rows),indent=2));print(json.dumps(rows))
