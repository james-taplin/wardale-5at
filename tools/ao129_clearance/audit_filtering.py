"""Measure the actual Blender coverage control under bilinear/mip sampling.

Pixel-centre absence alone isn't a coverage failure: thin faces may sample a
seeded/dilated same island. Conversely finite charts do not prove valid samples.
"""
from pathlib import Path
import json,hashlib,numpy as np
R=Path(r'B:\GitHub repo\ccl_5AT');P=R/'reference/cp129_polish/ao_clearance_v2';D=P/'full';inv=json.loads((P/'geometry-inventory.json').read_text());regions=json.loads((D/'regions.json').read_text())['regions'];out=[]
bary=np.array([[1/3,1/3,1/3],[.8,.1,.1],[.1,.8,.1],[.1,.1,.8],[.5,.5,0],[.5,0,.5],[0,.5,.5]],float)
def sample(image,uv):
 n=image.shape[0];q=uv*n-.5;lo=np.floor(q).astype(int);frac=q-lo;x0=lo[...,0].clip(0,n-1);y0=lo[...,1].clip(0,n-1);x1=(lo[...,0]+1).clip(0,n-1);y1=(lo[...,1]+1).clip(0,n-1);x=frac[...,0];y=frac[...,1]
 return image[y0,x0]*(1-x)*(1-y)+image[y0,x1]*x*(1-y)+image[y1,x0]*(1-x)*y+image[y1,x1]*x*y
for spec in regions:
 dest=D/spec['region'];c=json.loads((dest/'charts.json').read_text());b=json.loads((dest/'bake.json').read_text());fingerprint=hashlib.sha256((json.dumps(c,sort_keys=True)+json.dumps(inv,sort_keys=True)+'.45/.25/64/64/v128_actual_dilation').encode()).hexdigest();assert b['input_sha256']==fingerprint
 coverage=np.load(dest/'actual_dilated_coverage.npy').astype(float);rows=[];mips=[coverage]
 for i in range(1,5):mips.append(mips[-1].reshape(mips[-1].shape[0]//2,2,mips[-1].shape[1]//2,2).mean((1,3)))
 for r in c['rows']:
  z=np.load(r['chart_file']);src=np.load(inv['meshes'][str(r['mesh_id'])]['file']);mx=np.array(r['matrix']);v=src['vertices']@mx[:3,:3].T+mx[:3,3];tri=src['triangles'][z['mask']];area=np.linalg.norm(np.cross(v[tri[:,1]]-v[tri[:,0]],v[tri[:,2]]-v[tri[:,0]]),axis=1)*.5;uv=np.einsum('bc,fcd->fbd',bary,z['corner_uv'][z['mask']]);samples=[sample(image,uv) for image in mips];missing=np.min(samples[0],axis=1)<.99
  rows.append(dict(renderer=r['path'],area_m2=float(area.sum()),base_minimum_valid_bilinear_weight=float(samples[0].min()),faces_with_any_probe_below_99_percent=int(missing.sum()),their_area_m2=float(area[missing].sum()),area_percent=100*float(area[missing].sum()/max(area.sum(),1e-30)),mip_minimum_valid_weights=[float(s.min()) for s in samples],mip_mean_valid_weights=[float(s.mean()) for s in samples]))
 result=dict(region=spec['region'],actual_black_emission_coverage=True,probe_barycentrics=bary.tolist(),base_flagged_area_percent=100*sum(r['their_area_m2'] for r in rows)/sum(r['area_m2'] for r in rows),rows=rows,note='Mip masks detect fade into unbaked white, not AO discontinuity or wrong-island bleed. Static render seams/LOD/distance review still required. No whole-face neutralization from absence of pixel centres.')
 (dest/'filtering.json').write_text(json.dumps(result,indent=2));out.append({k:v for k,v in result.items() if k!='rows'});print(spec['region'],'base flagged area%',result['base_flagged_area_percent'],flush=True)
(D/'filtering-summary.json').write_text(json.dumps(dict(status='measured_actual_bake_dilation_requires_visual_mip_review',regions=out),indent=2))
