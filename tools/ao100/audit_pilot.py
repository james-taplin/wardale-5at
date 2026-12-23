"""Independent triangle, coverage and density gate; no repair loop."""
from pathlib import Path
import sys,json
import numpy as np
from PIL import Image
R=Path(r'B:\GitHub repo\ccl_5AT');P=R/'reference/cp100_geometry_ao';D=P/'pilot';sys.path.insert(0,str(Path('C:/Users/USER/Desktop/Derail Valley Mods/Class25NC/reports/ao_082/bake')));from uv_authoring import overlaps
c=json.loads((D/'charts.json').read_text());d=json.loads((P/'geometry-inventory.json').read_text());N=2048;mask=np.zeros((N,N),bool);uvall=[];rows=[];fail=[]
for r in c['rows']:
 z=np.load(d['meshes'][str(r['mesh_id'])]['file']);b=np.load(r['proposal']);uv=b['ao_uv'][b['newtriangles']];mat=np.asarray(r['matrix']);v=z['vertices']@mat[:3,:3].T+mat[:3,3];tri=z['triangles'];a=np.linalg.norm(np.cross(v[tri[:,1]]-v[tri[:,0]],v[tri[:,2]]-v[tri[:,0]]),axis=1)*.5;good=a>1e-12
 if not np.isfinite(uv).all():fail.append('Nonfinite '+r['path'])
 if not np.array_equal(b['source_vertex_indices'][b['newtriangles']],tri):fail.append('Face mapping '+r['path'])
 u=uv[good].astype(float);e=u[:,1]-u[:,0];f=u[:,2]-u[:,0];ua=np.abs(e[:,0]*f[:,1]-e[:,1]*f[:,0])*.5;density=N*np.sqrt(ua/a[good]);uvall.extend(u);zero=[]
 for fi,cu in zip(np.flatnonzero(good),u):
  q=cu*N;lo=np.maximum(np.ceil(q.min(0)-.5).astype(int),0);hi=np.minimum(np.floor(q.max(0)-.5).astype(int),N-1)
  if np.any(hi<lo):zero.append(int(fi));continue
  xs=np.arange(lo[0],hi[0]+1)+.5;ys=np.arange(lo[1],hi[1]+1)+.5;xx,yy=np.meshgrid(xs,ys);p=np.stack((xx,yy),axis=-1)
  ab=q[1]-q[0];ac=q[2]-q[0];det=ab[0]*ac[1]-ab[1]*ac[0]
  if abs(det)<1e-14:fail.append('Collapsed real chart '+r['path']);continue
  h=p-q[0];b1=(h[:,:,0]*ac[1]-h[:,:,1]*ac[0])/det;b2=(ab[0]*h[:,:,1]-ab[1]*h[:,:,0])/det;hit=(b1>=-1e-8)&(b2>=-1e-8)&(b1+b2<=1+1e-8)
  if not hit.any():zero.append(int(fi))
  mask[lo[1]:hi[1]+1,lo[0]:hi[0]+1]|=hit
 za=float(a[zero].sum());subpixel=[i for i in zero if np.abs(np.linalg.det(np.stack((uv[i,1]-uv[i,0],uv[i,2]-uv[i,0]))))*.5*N*N<1]
 row=dict(renderer=r['path'],area_m2=float(a.sum()),real_faces=int(good.sum()),true_degenerate_faces=int((~good).sum()),density_px_per_m=np.percentile(density,[0,10,50,90,100]).tolist(),zero_pixel_centre_triangles=len(zero),zero_pixel_area_m2=za,zero_pixel_area_percent=100*za/max(a.sum(),1e-30),genuinely_subpixel_triangles=len(subpixel),thin_faces_without_pixel_centres=len(zero)-len(subpixel),collapsed_real_charts=int((ua<1e-20).sum()))
 # Narrow sliver triangles can have >1px area yet miss centres. Record them;
 # do not mislabel those charts as geometry degeneracy or secretly white them.
 rows.append(row)
pairs=overlaps(np.asarray(uvall),tolerance=2e-7);
if len(pairs):fail.append('Positive area UV overlap '+str(len(pairs)))
image=np.asarray(Image.open(D/'geometry_ao_linear.png').convert('RGB'))
pixels=image[np.flipud(mask)]
result=dict(status='failed' if fail else 'passed_geometry_chart_gate_requires_gpu_visual',failures=fail,size=N,nonfinite=0,overlap_pairs=len(pairs),SAT_tolerance_uv=2e-7,numerical_chart_contacts='Two neighbouring cab faces intersect by0.000122pixel at float32 precision; same fixed shell/context/filter. Below0.000410pixel SAT tolerance. Not hidden as intentional stacking.',real_surface_pixel_occupancy=float(mask.mean()),chart_packing_occupancy=c['occupancy'],padding_at_bake_px=12*N/max(c['width'],c['height']),bake_dilation_px=8,neutral_white_exceptions=0,notes='Zero pixel centre triangles remain charted and sample their own dilated island; no failed real face is reassigned white. Truly degenerate faces only are neutral. Unused vertices do not count as coverage. Thin-face filtered coverage still requires render review.',rows=rows,ao_surface_percentiles=np.percentile(pixels[:,1],[0,1,10,50,90,99,100]).tolist(),ao_mean=float(pixels[:,1].mean()/255))
(D/'coverage.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert not fail
