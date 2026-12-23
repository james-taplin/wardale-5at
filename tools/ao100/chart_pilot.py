"""Bounded representative geometry charting. No paint/normal UV is changed."""
from pathlib import Path
import json,sys,hashlib
import numpy as np
import xatlas
R=Path(r'B:\GitHub repo\ccl_5AT');P=R/'reference/cp100_geometry_ao';d=json.loads((P/'geometry-inventory.json').read_text())
names=['engine/boiler/native_state_slot_0','engine/cab_shell/native_state_slot_0','engine/cab_shell/native_state_slot_1','coupling_rod_front_L/native_state_slot_0','engine/chassis_L/native_state_slot_1']
rows=[r for r in d['renderers'] if r['lod']==0 and any(n in r['path'] for n in names)];assert len(rows)==5,len(rows)
A=xatlas.Atlas();meshes=[]
for r in rows:
 z=np.load(d['meshes'][str(r['mesh_id'])]['file']);v=z['vertices'];t=z['triangles'];mat=np.asarray(r['matrix']);w=v@mat[:3,:3].T+mat[:3,3]
 areas=np.linalg.norm(np.cross(w[t[:,1]]-w[t[:,0]],w[t[:,2]]-w[t[:,0]]),axis=1)*.5;good=areas>1e-12
 # The rod's narrow working faces need more than the body-wide density.
 # Weight only disposable chart-area input; native/bake world geometry stays exact.
 weight=3.0 if 'coupling_rod_front_L/' in r['path'] else 1.0
 A.add_mesh((w*weight).astype(np.float32),t[good].astype(np.uint32));meshes.append((r,z,areas,good))
co=xatlas.ChartOptions();co.max_iterations=2
po=xatlas.PackOptions();po.resolution=2048;po.padding=12;po.bilinear=True;po.blockAlign=True
A.generate(chart_options=co,pack_options=po);print('atlas',A.width,A.height,'utilization',A.utilization,flush=True)
dest=P/'pilot';dest.mkdir(exist_ok=True);report=[]
for i,(r,z,areas,good) in enumerate(meshes):
 mapping,newt,u=A[i];u=np.asarray(u);assert np.isfinite(u).all() and u.min()>=0 and u.max()<=1
 if not np.array_equal(mapping[newt],z['triangles'][good]):raise ValueError('Native face corner correspondence changed')
 coords=np.full((len(z['triangles']),3,2),np.nan,dtype=np.float32);coords[good]=u[newt]
 # True zero-area source faces can be neutral. Any failed real face is fatal.
 assert np.isfinite(coords[good]).all();coords[~good]=(.999,.999)
 source=list(range(len(z['vertices'])));uv=np.full((len(source),2),.999,dtype=np.float32).tolist();seen={};used=set();out=[]
 for face,cu in zip(z['triangles'],coords):
  nt=[]
  for old,val in zip(face,cu):
   old=int(old);key=(old,*val.tolist())
   if key not in seen:
    idx=old if old not in used else len(source)
    if idx==len(source):source.append(old);uv.append(val.tolist())
    else:uv[idx]=val.tolist()
    seen[key]=idx;used.add(old)
   nt.append(seen[key])
  out.append(nt)
 file=dest/(str(r['renderer_id'])+'.npz');np.savez_compressed(file,source_vertex_indices=np.asarray(source),newtriangles=np.asarray(out),ao_uv=np.asarray(uv,dtype=np.float32))
 a=coords[good];ab=a[:,1]-a[:,0];ac=a[:,2]-a[:,0];ua=np.abs(ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0])*.5
 density=np.sqrt(ua*A.width*A.height/areas[good]);assert density.min()>30,(r['path'],density.min())
 rr=dict(r);rr.update(proposal=str(file),area_m2=float(areas.sum()),density_p0_p10_p50_p90_p100=np.percentile(density,[0,10,50,90,100]).tolist(),degenerate_faces=int((~good).sum()),real_faces=int(good.sum()),uv_area=float(ua.sum()),source_mesh_sha256=d['meshes'][str(r['mesh_id'])]['raw_sha256']);report.append(rr)
result=dict(status='charted_pilot_requires_bake_and_independent_coverage',width=A.width,height=A.height,occupancy=A.utilization,padding_texels=12,texel_space='world metres',rows=report,paint_uvs_untouched=True)
(dest/'charts.json').write_text(json.dumps(result,indent=2));print([(r['path'],r['density_p0_p10_p50_p90_p100']) for r in report])
