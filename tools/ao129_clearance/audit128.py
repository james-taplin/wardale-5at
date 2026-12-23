"""Independent128 actual bake/black-control/filtered/area AO review, by region."""
from pathlib import Path
import argparse,hashlib,json,time
import numpy as np
from audit_full import R,P,D,sha,audit_region
BARY=np.array([[1/3]*3,[.8,.1,.1],[.1,.8,.1],[.1,.1,.8],[.5,.5,0],[.5,0,.5],[0,.5,.5],[1,0,0],[0,1,0],[0,0,1]],dtype=np.float64)
BAKE_REVISION='.45/.25/64/64/v128_actual_dilation'

def sample(image,uv):
    n=image.shape[0];q=uv*n-.5;lo=np.floor(q).astype(np.int64);f=q-lo;x0=lo[...,0].clip(0,n-1);x1=(lo[...,0]+1).clip(0,n-1);y0=lo[...,1].clip(0,n-1);y1=(lo[...,1]+1).clip(0,n-1);x=f[...,0];y=f[...,1]
    return image[y0,x0]*(1-x)*(1-y)+image[y0,x1]*x*(1-y)+image[y1,x0]*(1-x)*y+image[y1,x1]*x*y

def far_outside_stats(raw,coverage):
    # Exclude two-pixel antialias boundaries from the unassigned-white control.
    cover=coverage.copy()
    for _ in range(2):
        q=cover.copy();q[1:]|=cover[:-1];q[:-1]|=cover[1:];q[:,1:]|=cover[:,:-1];q[:,:-1]|=cover[:,1:];cover=q
    minimum=1.;maximum=0.;total=0.;count=0
    for start in range(0,len(raw),128):
        x=np.asarray(raw[start:start+128])[~cover[start:start+128]]
        if len(x):minimum=min(minimum,float(x.min()));maximum=max(maximum,float(x.max()));total+=float(x.sum(dtype=np.float64));count+=len(x)
    return dict(pixels=count,minimum=minimum if count else None,maximum=maximum if count else None,mean=total/count if count else None,all_white_within_1e_5=bool(minimum>=1-1e-5)if count else None)

def review_region(name,corrected=False):
    dest=D/name
    if not(dest/'bake.json').exists():return dict(region=name,status='bake_not_complete')
    started=time.time();c=json.loads((dest/'charts.json').read_text(encoding='utf-8'));b=json.loads((dest/'bake.json').read_text(encoding='utf-8'));inv=json.loads((P/'geometry-inventory.json').read_text(encoding='utf-8'))
    expected=hashlib.sha256((json.dumps(c,sort_keys=True)+json.dumps(inv,sort_keys=True)+BAKE_REVISION).encode()).hexdigest()
    assert b['input_sha256']==expected,'Stale bake rejected: '+name
    assert b['actual_constant_black_coverage_control']and b['receiver_and_occluder_masks_distinct']and b['no_superposed_lods']
    assert sha(dest/'ao_linear.png')==b['image_sha256']
    coverage_path=dest/'coverage.json'
    coverage=json.loads(coverage_path.read_text(encoding='utf-8'))if coverage_path.exists()else None
    if coverage is None or coverage.get('charts_sha256')!=sha(dest/'charts.json'):coverage=audit_region(name)
    repair=None
    if corrected:
        repair=json.loads((dest/'local_repair.json').read_text(encoding='utf-8'))
        assert repair['status']=='passed_calibrated_visibility_and_base_probe_coverage'
        assert repair['source_bake_input_sha256']==b['input_sha256']
        assert repair['calibration_mean_absolute_error']<=.03 and repair['calibration_p95_absolute_error']<=.08
        assert all(g['passed']and g['samples']>=8 for g in repair['per_context_calibration'])
        assert all(sha(path)==digest for path,digest in repair['source_geometry_files_sha256'].items())
        assert sha(dest/'ao_linear_corrected.npy')==repair['corrected_image_sha256']
        assert sha(dest/'corrected_coverage.npy')==repair['corrected_coverage_sha256']
        assert all(sha(path)==digest for path,digest in repair['original_files_sha256'].items())
    raw=np.load(dest/('ao_linear_corrected.npy'if corrected else'ao_linear.npy'),mmap_mode='r');valid=np.load(dest/('corrected_coverage.npy'if corrected else'actual_dilated_coverage.npy'));surface=np.load(dest/'surface_pixel_mask.npy');n=c['width']
    assert raw.shape==valid.shape==surface.shape==(n,n)
    assert np.isfinite(raw).all()and raw.min()>=0 and raw.max()<=1.00001,'AO must be finite linear0..1'
    mips=[valid]
    for _ in range(4):
        previous=mips[-1];s=previous.shape[0];mips.append(previous.reshape(s//2,2,s//2,2).mean((1,3),dtype=np.float32))
    rows=[]
    for row in c['rows']:
        z=np.load(row['chart_file']);src=np.load(inv['meshes'][str(row['mesh_id'])]['file']);mx=np.asarray(row['matrix']);v=src['vertices']@mx[:3,:3].T+mx[:3,3];tri=src['triangles'][z['mask']];area=np.linalg.norm(np.cross(v[tri[:,1]]-v[tri[:,0]],v[tri[:,2]]-v[tri[:,0]]),axis=1)*.5
        uv=np.einsum('bc,fcd->fbd',BARY,z['corner_uv'][z['mask']]);weights=[sample(image,uv)for image in mips];values=sample(raw,uv);minimum=weights[0].min(1);missing=minimum<.99;core=weights[0][:,:7].min(1)<.99;vertex=weights[0][:,7:].min(1)<.99;mean=values.mean(1);total=float(area.sum());source_faces=np.flatnonzero(z['mask']);corner=z['corner_uv'][z['mask']];a=corner[:,1]-corner[:,0];d=corner[:,2]-corner[:,0];uv_area=np.abs(a[:,0]*d[:,1]-a[:,1]*d[:,0])*.5*n*n;bad=np.flatnonzero(missing)
        rows.append(dict(renderer=row['path'],renderer_id=row['renderer_id'],area_m2=total,minimum_AO=float(values.min()),maximum_AO=float(values.max()),area_weighted_mean_AO=float(np.dot(area,mean)/max(total,1e-30)),area_fraction_AO_below_095=float(area[mean<.95].sum()/max(total,1e-30)),area_fraction_AO_below_080=float(area[mean<.8].sum()/max(total,1e-30)),area_fraction_AO_above_099=float(area[mean>.99].sum()/max(total,1e-30)),base_minimum_valid_bilinear_weight=float(weights[0].min()),base_faces_any_probe_below_099=int(missing.sum()),base_flagged_area_m2=float(area[missing].sum()),core7_flagged_faces=int(core.sum()),core7_flagged_area_m2=float(area[core].sum()),core7_minimum_valid_weight=float(weights[0][:,:7].min()),vertex_only_flagged_faces=int((vertex&~core).sum()),vertex_only_flagged_area_m2=float(area[vertex&~core].sum()),first_bad_faces=[dict(source_face=int(source_faces[i]),area_m2=float(area[i]),uv_texel_area=float(uv_area[i]),nominal_density_px_per_m=float(np.sqrt(uv_area[i]/area[i])),probe_weights=weights[0][i].tolist(),corner_uv=corner[i].tolist())for i in bad[:25]],mip_minimum_valid_weights=[float(w.min())for w in weights],mip_mean_valid_weights=[float(w.mean())for w in weights],mip_flagged_area_m2=[float(area[(w<.99).any(1)].sum())for w in weights],mip_flagged_area_below_090_m2=[float(area[(w<.9).any(1)].sum())for w in weights],worst_mip_probes=[dict(level=level,source_face=int(source_faces[np.unravel_index(w.argmin(),w.shape)[0]]),probe=int(np.unravel_index(w.argmin(),w.shape)[1]),minimum_valid_weight=float(w.min()),source_face_area_m2=float(area[np.unravel_index(w.argmin(),w.shape)[0]]),effective_density_px_per_m=float(np.sqrt(uv_area[np.unravel_index(w.argmin(),w.shape)[0]]/area[np.unravel_index(w.argmin(),w.shape)[0]])/(2**level)),UV=uv[np.unravel_index(w.argmin(),w.shape)].tolist())for level,w in enumerate(weights)],mip_area_weighted_mean_valid_weights=[float(np.dot(area,w.mean(1))/max(total,1e-30))for w in weights],shared_fixed_reference_lod=row.get('shared_fixed_reference_lod')))
    total=sum(r['area_m2']for r in rows);flagged=sum(r['base_flagged_area_m2']for r in rows);pixels=raw[surface];holes=surface&~valid;hole_count=int(holes.sum());hole_mean=float(raw[holes].mean())if hole_count else None
    surface_stats=dict(pixels=int(surface.sum()),quantiles=np.percentile(pixels,[0,1,5,50,95,99,100]).tolist(),mean=float(pixels.mean()),fraction_below_095=float((pixels<.95).mean()),fraction_below_080=float((pixels<.8).mean()),fraction_above_099=float((pixels>.99).mean()))
    white=far_outside_stats(raw,valid)
    status='passed_linear_AO_and_actual_base_coverage_requires_visual_mip_review'if flagged==0 and white['all_white_within_1e_5']else'coverage_or_unassigned_white_requires_diagnosis'
    selected=[r for r in rows if any(k in r['renderer']for k in ['Artwork106_front_shell','Artwork106 heater casings','Artwork124_black_tread','Control regulator','Control train_brake','Control atomiser','Control blower','coupling_rod','connecting_rod','5AT mainframe','cab_shell','tender_body','Cab106 WATER rounded'])]
    result=dict(status=status,region=name,source_variant='calibrated_chart_owned_visibility_repair'if corrected else'immutable_raw_GPU_bake',corrected_repair_receipt_sha256=sha(dest/'local_repair.json')if corrected else None,size=n,input_sha256=b['input_sha256'],charts_sha256=sha(dest/'charts.json'),actual_black_emission_raw_control=True,coverage_includes_calibrated_cpu_visibility_repair=corrected,probe_barycentrics=BARY.tolist(),raw_linear_range=[float(raw.min()),float(raw.max())],surface_pixel_occupancy=float(surface.mean()),actual_dilated_fraction=float(valid.mean()),surface_AO=surface_stats,receiver_pixel_centres_unbaked=hole_count,receiver_pixel_centres_unbaked_percent=100*hole_count/max(int(surface.sum()),1),unbaked_receiver_pixels_mean_AO=hole_mean,charted_area_m2=total,area_weighted_mean_AO=sum(r['area_weighted_mean_AO']*r['area_m2']for r in rows)/max(total,1e-30),base_flagged_area_m2=flagged,base_flagged_area_percent=100*flagged/max(total,1e-30),core7_flagged_area_m2=sum(r['core7_flagged_area_m2']for r in rows),core7_flagged_area_percent=100*sum(r['core7_flagged_area_m2']for r in rows)/max(total,1e-30),vertex_only_flagged_area_m2=sum(r['vertex_only_flagged_area_m2']for r in rows),minimum_base_valid_weight=min(r['base_minimum_valid_bilinear_weight']for r in rows),mip_minimum_valid_weights=[min(r['mip_minimum_valid_weights'][i]for r in rows)for i in range(5)],mip_flagged_face_area_percent=[100*sum(r['mip_flagged_area_m2'][i]for r in rows)/max(total,1e-30)for i in range(5)],mip_flagged_face_area_below_090_percent=[100*sum(r['mip_flagged_area_below_090_m2'][i]for r in rows)/max(total,1e-30)for i in range(5)],mip_area_weighted_mean_valid_weights=[sum(r['mip_area_weighted_mean_valid_weights'][i]*r['area_m2']for r in rows)/max(total,1e-30)for i in range(5)],unassigned_exposed_white=white,approved_neutral_exception_faces=coverage['neutral_exception_faces'],approved_neutral_exception_area_m2=coverage['neutral_exception_area_m2'],approved_neutral_exception_nominal_texel_area=coverage['neutral_exception_nominal_texel_area'],selected_current_surfaces=selected,rows=rows,elapsed_seconds=time.time()-started,limits=['Packed shader selector0/GPU white sampling is an exported-stage check, not established by neutral chart coordinates alone.','Coverage control/mips detect fade into unbaked white, not different-island AO contamination. Padding plus visual seams/mip review remain required.','Area AO quadrature uses10 barycentric probes per face; exact pixel statistics are atlas-weighted rather than world-area-weighted.','Shared fixed referenceLOD0 shading remains an explicit lowerLOD static-neighbour approximation.','No Unity shader colour-space/GPU, animation, repaint, brake-emission, weather, VR, save or gameplay acceptance from this CPU audit.'])
    (dest/('ao-coverage-review-corrected.json'if corrected else'ao-coverage-review.json')).write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(name,'AO_REVIEW',status,'AOmean',round(result['area_weighted_mean_AO'],4),'baseflag%',round(result['base_flagged_area_percent'],7),flush=True);return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--region');ap.add_argument('--corrected',action='store_true');args=ap.parse_args();names=[args.region]if args.region else[p.parent.name for p in sorted(D.glob('*/bake.json'))]
    for name in names:review_region(name,args.corrected)
    reports=[]
    for p in sorted(D.glob('*/ao-coverage-review*.json')):
        j=json.loads(p.read_text(encoding='utf-8'));reports.append({k:v for k,v in j.items()if k not in ['rows']})
    (P/'pilot-coverage-review.json').write_text(json.dumps(dict(status='independent_completed_region_CPU_coverage_and_AO_review',regions=reports,pending_regions=[p.parent.name for p in sorted(D.glob('*/charts.json'))if not(p.parent/'bake.json').exists()]),indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
