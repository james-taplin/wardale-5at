"""Bound only offending low-LOD chart ranges to their existing LOD0 range.

No global atlas repack, wrapping or per-vertex clamp. Chart-wise affine maps
retain positive paint area and report the exact displacement/density change.
"""
from pathlib import Path
import json
import numpy as np
R=Path(__file__).resolve().parents[2];P=R/'reference/cp112_part2'

def main():
 inv=json.loads((P/'paint-input.json').read_text());canonical={};results=[]
 for kind in ['boiler','fairing']:
  row=next(r for r in inv['rows']if r['kind']==kind and r['name'].endswith('0'));b=np.load(P/(str(row['mesh'])+'-projected.npz'));ranges={}
  for chart in np.unique(b['chart']):
   indices=np.unique(b['triangles'][b['chart']==chart]);q=b['uv0'][indices];ranges[int(chart)]=(q.min(0),q.max(0))
  canonical[kind]=ranges
 for row in inv['rows']:
  file=P/(str(row['mesh'])+'-projected.npz');b=dict(np.load(file));uv=b['uv0'].copy();old=uv.copy();changes=[]
  for chart in np.unique(b['chart']):
   indices=np.unique(b['triangles'][b['chart']==chart]);q=uv[indices];low,high=q.min(0),q.max(0)
   if np.all(low>=0)and np.all(high<=1):continue
   assert not row['name'].endswith('0'),'Canonical paint field must fit atlas first'
   assert int(chart)in canonical[row['kind']],('Low LOD picked a donor chart absent in LOD0',row['name'],int(chart))
   target_low,target_high=canonical[row['kind']][int(chart)];scale=np.ones(2);offset=np.zeros(2)
   for axis in range(2):
    if low[axis]>=0 and high[axis]<=1:continue
    assert high[axis]>low[axis] and target_high[axis]>target_low[axis]
    scale[axis]=(target_high[axis]-target_low[axis])/(high[axis]-low[axis]);offset[axis]=target_low[axis]-scale[axis]*low[axis]
   assert np.all(scale>.75)and np.all(scale<1.25),('Unacceptable local density change',row['name'],chart,scale)
   uv[indices]=q*scale+offset;changes.append(dict(chart=int(chart),scale=scale.tolist(),max_shift_4k_px=float(np.abs(uv[indices]-q).max()*4096)))
  assert np.isfinite(uv).all()and uv.min()>=0 and uv.max()<=1
  b['uv0']=uv;np.savez_compressed(file,**b);d=np.load(row['file']);points=d['vertices'][d['triangles']];q=uv[b['triangles']].astype('f8');a=np.linalg.norm(np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0]),axis=1)*.5;x=q[:,1]-q[:,0];y=q[:,2]-q[:,0];ua=np.abs(x[:,0]*y[:,1]-x[:,1]*y[:,0])*.5;bad=(ua<1e-14)&(a>1e-12)
  assert not bad.any(),('Paint area collapsed at export precision',row['name'],int(bad.sum()),float(a[bad].sum()))
  result=dict(name=row['name'],changes=changes,vertices_outside_atlas=0,collapsed_triangles=0,max_uv_shift_px_4k=float(np.abs(uv-old).max()*4096),density_rms_4k=float(np.sqrt(ua.sum()*4096**2/a.sum())),density_rms_2k=float(np.sqrt(ua.sum()*2048**2/a.sum())),status='bounded_projection_pilot_not_visual_acceptance');results.append(result);print(json.dumps(result))
 (P/'bounded-projection.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()
