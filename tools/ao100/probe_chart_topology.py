"""Local diagnosis only: exact/one-micrometre UV-guide seam connectivity."""
from pathlib import Path
import json,numpy as np,xatlas
R=Path(r'B:\GitHub repo\ccl_5AT');P=R/'reference/cp100_geometry_ao';d=json.loads((P/'geometry-inventory.json').read_text());rows=[]
for r in d['renderers']:
 if r['lod']!=0 or not any('/'+n+'/native_state_slot_0_5AT_engine_surface' in r['path'] for n in ['cab_shell','battery_box','fairing_valance']):continue
 z=np.load(d['meshes'][str(r['mesh_id'])]['file']);mx=np.asarray(r['matrix']);w=z['vertices']@mx[:3,:3].T+mx[:3,3];tri=z['triangles'];area=np.linalg.norm(np.cross(w[tri[:,1]]-w[tri[:,0]],w[tri[:,2]]-w[tri[:,0]]),axis=1)*.5;good=area>1e-12;row=dict(renderer=r['path'],tests=[])
 for quant in [None,1e6]:
  keys=w if quant is None else np.rint(w*quant).astype(np.int64);_,unique,ids=np.unique(keys,axis=0,return_index=True,return_inverse=True);gt=ids[tri[good]];collapsed=((gt[:,0]==gt[:,1])|(gt[:,0]==gt[:,2])|(gt[:,1]==gt[:,2]));delta=np.linalg.norm(w-w[unique][ids],axis=1)
  if collapsed.any():row['tests'].append(dict(quant=quant,collapsed_real_faces=int(collapsed.sum()),max_guide_delta_m=float(delta.max())));continue
  a=xatlas.Atlas();a.add_mesh(w[unique].astype(np.float32),gt.astype(np.uint32));co=xatlas.ChartOptions();co.max_iterations=2;po=xatlas.PackOptions();po.resolution=512;po.texels_per_unit=5;po.padding=2;a.generate(chart_options=co,pack_options=po)
  row['tests'].append(dict(quant=quant,charts=a.chart_count,input_vertices=len(w),guide_vertices=len(unique),max_guide_delta_m=float(delta.max()),collapsed_real_faces=0))
 rows.append(row)
(P/'full/chart-topology-diagnosis.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
