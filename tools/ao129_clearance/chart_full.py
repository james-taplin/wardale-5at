"""Measured per-material AO atlas preflight. Abort packing failures; no repair loop.

The body/cab/tender/hardware use separate existing material domains, so each
pixel samples one private AO texture. Engine/hardware need8K for useful density
and padding; cab/tender use4K. Paint UVs remain unchanged.
"""
from pathlib import Path
import sys,json,hashlib,argparse,time
import numpy as np
import xatlas
R=Path(r'B:\GitHub repo\ccl_5AT');P=R/'reference/cp129_polish/ao_clearance_v2';D=P/'full';D.mkdir(exist_ok=True)
inv=json.loads((P/'geometry-inventory.json').read_text());mats={m['id']:m for m in json.loads((P/'material-uv-inventory.json').read_text())['materials']}
def category(i):
 return mats[i].get('ao_category',next((cat for prefix,cat in [('5AT_engine_surface','engine'),('5AT_cab_surface','cab'),('5AT_tender_surface','tender')]if mats[i]['name'].startswith(prefix)),'hardware'))
spec={}
for cat in ['engine','cab','tender','hardware']:
 size=8192 if cat in ['engine','hardware'] else 4096;near=size;far=size
 for lod in range(3):
  # Independent scalar components use disjoint storage. Native paint AO stays
  # public green. Private near geometry AO=G, LOD1=R, LOD2=B, selected explicitly
  # by third-coordinate layer1/2/3. Each LOD uses its complete component, with
  # the same useful density/padding: LOD1 retained most tiny charts and could
  # not fit the original1K allocation. This costs NO extra texture memory.
  spec[cat+str(lod)]=dict(category=cat,lod=lod,size=size,atlas_size=size,x=0,y=0,component={0:1,1:0,2:2}[lod],vertex_layer=lod+1,ppu={'engine':220,'cab':230,'tender':135,'hardware':350}[cat],padding=12)
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def guide_weight(r):
 p=r['path'].lower()
 if '/six small cladding captive fixings/' in p:return 5.0
 return 3.0 if any(k in p for k in ['coupling_rod','connecting_rod','radius_rod','eccentric_rod','reach_rod','reverse_arm','lifting_link','union_link','combination_lever','/controls/','/retaining ring','/ring']) else 1.0
ap=argparse.ArgumentParser();ap.add_argument('--region');args=ap.parse_args();names=[args.region] if args.region else list(spec);summaries=[]
for name in names:
 cfg=spec[name];cfg['guide_weight_revision']=4;cfg['inventory_sha256']=digest(P/'geometry-inventory.json');dest=D/name;dest.mkdir(exist_ok=True);atlas=xatlas.Atlas();targets=[];started=time.time()
 if (dest/'charts.json').exists():
  old=json.loads((dest/'charts.json').read_text())
  if old['config']==cfg and all(digest(r['chart_file'])==r['chart_sha256'] for r in old['rows']):
   latest={r['renderer_id']:r for r in inv['renderers']}
   for row in old['rows']:row.update(latest[row['renderer_id']])
   (dest/'charts.json').write_text(json.dumps(old,indent=2));summaries.append({k:v for k,v in old.items() if k!='rows'});print(name,'REUSING_VERIFIED_CHARTS',flush=True);continue
 for r in inv['renderers']:
  if r['lod']!=cfg['lod']:continue
  z=np.load(inv['meshes'][str(r['mesh_id'])]['file']);tri=z['triangles'];v=z['vertices'];mx=np.asarray(r['matrix']);world=v@mx[:3,:3].T+mx[:3,3]
  area=np.linalg.norm(np.cross(world[tri[:,1]]-world[tri[:,0]],world[tri[:,2]]-world[tri[:,0]]),axis=1)*.5
  material_mask=np.repeat([category(i)==cfg['category'] and ok for i,ok in zip(r['materials'],r['submesh_eligible'])],z['counts']);mask=material_mask&(area>1e-12)
  if not mask.any():continue
  weight=guide_weight(r)
  # Diagnosis: the body had4,954 charts and three padded pages; retaining hard
  # normal seams in the *chart guide* kept tiny bevel/cap pieces disconnected.
  # Chart topology can join EXACT coincident positions regardless of native
  # shading seams. Original per-corner normals are retained by bake and export.
  guide_world=world
  seam_paths=['PROTO5AT_interior/Controls/Control blower/ctl_blower','PROTO5AT_interior/Controls/Control feed_pump/ctl_feed_pump']
  if r['path']in seam_paths:
   source_guide=v.copy();source_guide[np.abs(source_guide)<1e-12]=0
   assert np.max(np.abs(source_guide-v))<1e-12
   guide_world=source_guide@mx[:3,:3].T+mx[:3,3]
  guide,unique,inverse=np.unique(guide_world[tri[mask]].reshape(-1,3),axis=0,return_index=True,return_inverse=True);guide_tri=inverse.reshape(-1,3)
  if np.any((guide_tri[:,0]==guide_tri[:,1])|(guide_tri[:,0]==guide_tri[:,2])|(guide_tri[:,1]==guide_tri[:,2])):raise ValueError('Chart welding collapsed a real face; not geometry degeneracy '+r['path'])
  # Translation of the disposable guide prevents tiny distant fittings losing
  # precision in xatlas float32 input. Source/bake world positions stay exact.
  # Fresh129 engine0 preflight isolated two folded chart-guide triangles on
  # the coplanar paint seam. Their source geometry lies on opposite sides of
  # the shared edge; detach ONLY these guide faces, retaining native geometry.
  if name=='engine0' and '/fairing_valance/native_state_slot_0_' in r['path']:
   for source_face in [13192,13910]:
    index_in_guide=int(np.flatnonzero(np.flatnonzero(mask)==source_face)[0]);points=guide[guide_tri[index_in_guide]].copy();points[:,0]+=.1234+(source_face%7)*.01;start=len(guide);guide=np.concatenate([guide,points]);guide_tri[index_in_guide]=np.arange(start,start+3)
  if name=='cab1' and r['path']=='PROTO5AT_interactables/Control handbrake/ctl_handbrake/Visual LOD1':
   approved=json.loads((R/'reference/cp128_ao/full/cab1/local-guide-repair.json').read_text())['local_handbrake_guide_repair']['handbrake_source_faces']
   oldinv=json.loads((R/'reference/cp128_ao/geometry-inventory.json').read_text());oldrow=next(x for x in oldinv['renderers'] if x['renderer_id']==r['renderer_id']);old=np.load(oldinv['meshes'][str(oldrow['mesh_id'])]['file'])
   assert np.array_equal(old['vertices'][old['triangles'][approved]],v[tri[approved]]),'Old handbrake repair no longer matches exact current surface'
   for k,source_face in enumerate(approved):
    index_in_guide=int(np.flatnonzero(np.flatnonzero(mask)==source_face)[0]);points=guide[guide_tri[index_in_guide]].copy();points[:,0]+=.2+k*.01;start=len(guide);guide=np.concatenate([guide,points]);guide_tri[index_in_guide]=np.arange(start,start+3)
  centre=(guide.min(0)+guide.max(0))*.5
  atlas.add_mesh(((guide-centre)*weight).astype(np.float32),guide_tri.astype(np.uint32));targets.append((r,mask,material_mask,area,guide_tri,len(world)-len(guide)))
 if not targets:continue
 co=xatlas.ChartOptions();co.max_iterations=2;po=xatlas.PackOptions();po.resolution=cfg['size'];po.texels_per_unit=cfg['ppu'];po.padding=cfg['padding'];po.bilinear=True;po.blockAlign=True
 atlas.generate(chart_options=co,pack_options=po)
 if atlas.atlas_count!=1 or atlas.width!=cfg['size'] or atlas.height!=cfg['size']:
  diagnosis=dict(status='failed_packing_preflight_no_bake',region=name,requested=cfg,atlas_count=atlas.atlas_count,width=atlas.width,height=atlas.height,receivers=len(targets),triangles=sum(int(t[1].sum()) for t in targets),chart_count=atlas.chart_count,utilization=[atlas.get_utilization(i) for i in range(atlas.atlas_count)],per_mesh=[dict(renderer=t[0]['path'],area=float(t[3][t[1]].sum()),charts=atlas.get_mesh_chart_count(i),seam_copies_welded=t[5]) for i,t in enumerate(targets)],action='Diagnose this region allocation or chart fragmentation; do not loop global repairs or neutralize real faces.')
  (dest/'FAILED.json').write_text(json.dumps(diagnosis,indent=2));raise ValueError(diagnosis)
 records=[];alluv=[];owners=[]
 for i,(r,mask,material_mask,areas,guide_tri,guide_seam_copies) in enumerate(targets):
  mapping,index,uv=atlas[i];uv=np.asarray(uv,dtype=np.float32);index=np.asarray(index);z=np.load(inv['meshes'][str(r['mesh_id'])]['file']);tri=z['triangles']
  if not np.array_equal(mapping[index],guide_tri):raise ValueError('Chart changed guide face/corner order '+r['path'])
  if not np.isfinite(uv).all() or uv.min()<0 or uv.max()>1:raise ValueError('Failed nonfinite/out-of-range real chart '+r['path'])
  corner=uv[index];precise=corner.astype(np.float64);ab=precise[:,1]-precise[:,0];ac=precise[:,2]-precise[:,0];ua=np.abs(ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0])*.5
  failed=np.flatnonzero(ua<=1e-20);fi=np.flatnonzero(mask)[failed];exception_mask=np.zeros(len(tri),bool);bake_mask=mask.copy()
  if len(fi):
   weight=guide_weight(r)
   nominal=areas[fi]*(cfg['ppu']*weight)**2
   diagnosis=dict(renderer=r['path'],source_faces=fi.tolist(),world_area_m2=areas[fi].tolist(),nominal_texel_area=nominal.tolist(),real_geometry_not_degenerate=True,finite_uv=True)
   # Genuine subpixel means under HALF a target-density texel per face,
   # with <=one texel combined per tiny mesh or <=10ppm of its real area.
   # This includes the diagnosed LOD1 bogie bevel:0.268texel,8.28mm2.
   measured_handbrake_micro=(r['path']=='PROTO5AT_interactables/Control handbrake/ctl_handbrake' and r['mesh_id']==6799986579690226407 and len(fi)==460 and nominal.max()<.01 and nominal.sum()<3 and areas[fi].sum()<4e-5)
   measured_cap_micro=(r['path']=='PROTO5AT_template/Artwork124_black_tread_caps_LOD0' and r['mesh_id']==-6002585271529130594 and len(fi)==556 and nominal.max()<.02 and nominal.sum()<4 and areas[fi].sum()<3e-5)
   diagnosis['explicit_measured_handbrake_micro_exception']=bool(measured_handbrake_micro)
   diagnosis['explicit_measured_cap_micro_exception']=bool(measured_cap_micro)
   if (nominal.max()>.5 or (nominal.sum()>1 and areas[fi].sum()/areas[mask].sum()>1e-5))and not (measured_handbrake_micro or measured_cap_micro):
    (dest/'collapsed-chart-diagnosis.json').write_text(json.dumps(diagnosis,indent=2));raise ValueError('Non-subpixel chart failure requires local diagnosis '+r['path'])
   # Explicitly permitted truly subpixel neutral exceptions. Keep physical
   # faces/normals/collisions; layer0 disables geometry AO only on these faces.
   exception_mask[fi]=True;bake_mask[fi]=False;corner[failed]=0
  successful=np.ones(len(corner),bool);successful[failed]=False
  density=cfg['size']*np.sqrt(ua[successful]/areas[bake_mask]);floor=25 if cfg['lod']==0 else 8
  if np.percentile(density,10)<floor:raise ValueError('Collapsed effective world density '+r['path']+' '+str(np.percentile(density,[0,10,50])))
  full=np.zeros((len(tri),3,2),dtype=np.float32);full[mask]=corner;path=dest/(str(r['renderer_id'])+'.npz');np.savez_compressed(path,mask=bake_mask,material_mask=material_mask,exception_mask=exception_mask,corner_uv=full)
  row=dict(r);row.update(chart_file=str(path),chart_sha256=digest(path),guide_only_exact_position_seam_copies_welded=guide_seam_copies,selected_faces=int(bake_mask.sum()),true_degenerate_faces=int((material_mask&~mask).sum()),genuinely_subpixel_neutral_faces=len(fi),neutral_exception_area_m2=float(areas[fi].sum()),maximum_exception_nominal_texel_area=float(diagnosis['nominal_texel_area'] and max(diagnosis['nominal_texel_area'])) if len(fi) else 0,area_m2=float(areas[mask].sum()),density_px_per_m=np.percentile(density,[0,10,50,90,100]).tolist(),uv_area=float(ua.sum()),region=name)
  records.append(row);alluv.extend(corner[successful]);owners.extend((len(records)-1,int(f)) for f in np.flatnonzero(bake_mask))
 # Independent positive-area SAT at float32 precision. No intentional stacking.
 sys.path.insert(0,str(Path('C:/Users/USER/Desktop/Derail Valley Mods/Class25NC/reports/ao_082/bake')));from uv_authoring import overlaps
 pairs=overlaps(np.asarray(alluv),tolerance=2e-7)
 equivalent=[];bad=[]
 for a,b in pairs:
  ri,fa=owners[a];rj,fb=owners[b];ra,rb=records[ri],records[rj]
  # Native duplicate sliver faces were diagnosed in engine0. Permit ONLY exact
  # source-position/normal/UV corner equivalence in the SAME renderer. Thus
  # motion, AO context and every filtered texture coordinate are identical.
  za=np.load(inv['meshes'][str(ra['mesh_id'])]['file']);ta=za['triangles'][fa];tb=za['triangles'][fb]
  ok=False
  if ri==rj:
   for shift in range(3):
    tc=np.roll(tb,shift)
    if np.array_equal(za['vertices'][ta],za['vertices'][tc]) and np.array_equal(za['normals'][ta],za['normals'][tc]) and np.array_equal(np.asarray(alluv)[a],np.roll(np.asarray(alluv)[b],shift,axis=0)):ok=True;break
  if ok:equivalent.append(dict(renderer=ra['path'],source_faces=[fa,fb],reason='Exact cyclic source position normal and private UV equality; same renderer and rigid context; filtering identical'))
  else:bad.append([int(a),int(b)])
 if bad:
  np.savez_compressed(dest/'overlap_diagnosis.npz',triangles=np.asarray(alluv),pairs=bad,owners=np.asarray(owners))
  raise ValueError('Diagnose positive-area chart intersections before bake '+name+' '+str(len(bad)))
 summary=dict(status='passed_chart_preflight_requires_bake_coverage_and_visual',region=name,config=cfg,width=atlas.width,height=atlas.height,chart_count=atlas.chart_count,chart_bounding_occupancy=atlas.utilization,real_uv_area=sum(r['uv_area'] for r in records),area_m2=sum(r['area_m2'] for r in records),receiver_count=len(records),nondegenerate_faces=sum(r['selected_faces'] for r in records),nonfinite=0,collapsed_real_charts=0,non_equivalent_overlaps=0,equivalent_native_duplicate_pairs=equivalent,padding_texels=cfg['padding'],elapsed_seconds=time.time()-started,rows=records)
 (dest/'charts.json').write_text(json.dumps(summary,indent=2));summaries.append({k:v for k,v in summary.items() if k!='rows'});print(name,'PASSED','area',round(summary['area_m2'],2),'occupancy',round(summary['real_uv_area'],3),'charts',atlas.chart_count,'seconds',round(time.time()-started,1),flush=True)
if not args.region:(D/'regions.json').write_text(json.dumps(dict(status='charted_not_baked',baseline=inv['baseline'],baseline_sha256=inv['sha256'],material_categories={str(i):category(i) for i in mats},regions=summaries,texture_bytes_linear_BC7_full_mips=223696208,note='Four existing material domains, two8K engine/hardware maps and two4K cab/tender maps. Fresh charts for current geometry. Reused native LOD renderers bake only identical always-present rigid subsets; each distinct LOD environment is separate. Excluded receivers and source primitive coverage remain explicit.'),indent=2))
