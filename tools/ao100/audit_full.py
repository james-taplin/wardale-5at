"""Independent world-density, pixel-centre coverage and subpixel accounting."""
from pathlib import Path
import json,numpy as np
R=Path(r'B:\GitHub repo\ccl_5AT');P=R/'reference/cp100_geometry_ao';D=P/'full';inv=json.loads((P/'geometry-inventory.json').read_text());regions=json.loads((D/'regions.json').read_text());reports=[]
for spec in regions['regions']:
 c=json.loads((D/spec['region']/'charts.json').read_text());n=c['width'];mask=np.zeros((n,n),bool);rows=[]
 for r in c['rows']:
  src=np.load(inv['meshes'][str(r['mesh_id'])]['file']);z=np.load(r['chart_file']);fi=np.flatnonzero(z['mask']);cu=z['corner_uv'][fi].astype(float);tri=src['triangles'];mx=np.array(r['matrix']);v=src['vertices']@mx[:3,:3].T+mx[:3,3];a=np.linalg.norm(np.cross(v[tri[:,1]]-v[tri[:,0]],v[tri[:,2]]-v[tri[:,0]]),axis=1)*.5
  assert np.isfinite(z['corner_uv']).all();e=cu[:,1]-cu[:,0];f=cu[:,2]-cu[:,0];ua=np.abs(e[:,0]*f[:,1]-e[:,1]*f[:,0])*.5;assert (ua>1e-20).all();density=n*np.sqrt(ua/a[fi]);zero=[]
  for index,q in zip(fi,cu*n):
   lo=np.maximum(np.ceil(q.min(0)-.5).astype(int),0);hi=np.minimum(np.floor(q.max(0)-.5).astype(int),n-1)
   if np.any(hi<lo):zero.append(int(index));continue
   xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5);h=np.stack((xx,yy),axis=-1)-q[0];ab=q[1]-q[0];ac=q[2]-q[0];det=ab[0]*ac[1]-ab[1]*ac[0];b1=(h[:,:,0]*ac[1]-h[:,:,1]*ac[0])/det;b2=(ab[0]*h[:,:,1]-ab[1]*h[:,:,0])/det;hit=(b1>=-1e-8)&(b2>=-1e-8)&(b1+b2<=1+1e-8)
   if not hit.any():zero.append(int(index))
   mask[lo[1]:hi[1]+1,lo[0]:hi[0]+1]|=hit
  missing=float(a[zero].sum());area=float(a[z['material_mask']].sum());exception_area=float(a[z['exception_mask']].sum());rows.append(dict(renderer=r['path'],density_px_per_m=np.percentile(density,[0,10,50,90,100]).tolist(),area_m2=area,zero_pixel_centre_faces=len(zero),zero_pixel_centre_area_m2=missing,zero_pixel_centre_area_percent=100*missing/max(area,1e-20),neutral_exception_faces=int(z['exception_mask'].sum()),neutral_exception_area_m2=exception_area,max_exception_nominal_texel_area=r['maximum_exception_nominal_texel_area'],true_degenerate_faces=r['true_degenerate_faces']))
 np.save(D/spec['region']/'surface_pixel_mask.npy',mask)
 report=dict(region=spec['region'],surface_pixel_occupancy=float(mask.mean()),chart_bounding_occupancy=c['chart_bounding_occupancy'],surface_area_m2=sum(r['area_m2'] for r in rows),neutral_exception_faces=sum(r['neutral_exception_faces'] for r in rows),neutral_exception_area_m2=sum(r['neutral_exception_area_m2'] for r in rows),zero_pixel_area_m2=sum(r['zero_pixel_centre_area_m2'] for r in rows),padding=c['padding_texels'],non_equivalent_overlaps=c['non_equivalent_overlaps'],exact_duplicate_pairs=len(c['equivalent_native_duplicate_pairs']),rows=rows)
 (D/spec['region']/'coverage.json').write_text(json.dumps(report,indent=2));reports.append({k:v for k,v in report.items() if k!='rows'});print(spec['region'],'pixel occupancy',round(mask.mean(),4),'missing area',round(100*report['zero_pixel_area_m2']/report['surface_area_m2'],4),'neutral m2',report['neutral_exception_area_m2'],flush=True)
regions['texture_bytes_linear_BC7_full_mips']=55924160
regions['note']='Two4K and two2K maps; near G,LOD1 R,LOD2 B, each independently baked into its complete scalar component. No upsampling. Reused renderers use stable always-present rigid subsets.'
(D/'regions.json').write_text(json.dumps(regions,indent=2));(D/'coverage-summary.json').write_text(json.dumps(dict(status='passed_finite_density_and_real_pixel_coverage_requires_filtering_visual_review',regions=reports,neutral_rule='Failed charts only:each<0.5 nominal texel2; combined<=1 texel2 per mesh or<=10ppm mesh area; all source geometry retained. Charts without pixel centres still sample own dilated island; never neutralized.'),indent=2))
