"""Independent current128 world-density, surface pixels and exception audit.

Works region-by-region before the complete bake exists. Does not edit charts,
source geometry, bake images or the region allocation manifest.
"""
from pathlib import Path
import argparse,hashlib,json,time
import numpy as np
R=Path(__file__).resolve().parents[2];P=R/'reference/cp129_polish/ao_clearance_v2';D=P/'full'

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def guide_weight(row):
    p=row['path'].lower()
    if '/six small cladding captive fixings/'in p:return 5.
    return 3. if any(k in p for k in ['coupling_rod','connecting_rod','radius_rod','eccentric_rod','reach_rod','reverse_arm','lifting_link','union_link','combination_lever','/controls/','/retaining ring','/ring'])else 1.

def exception_policy(row,cfg,area,selected,exception):
    indices=np.flatnonzero(exception)
    if not len(indices):return dict(kind='none',count=0,area_m2=0.,nominal_texel_area_sum=0.,maximum_nominal_texel_area=0.)
    nominal=area[indices]*(cfg['ppu']*guide_weight(row))**2;total=float(area[indices].sum())
    ordinary=nominal.max()<=.5 and(nominal.sum()<=1 or total/max(float(area[selected].sum()),1e-30)<=1e-5)
    hand=(row['path']=='PROTO5AT_interactables/Control handbrake/ctl_handbrake'and row['mesh_id']==6799986579690226407 and len(indices)==460 and nominal.max()<.01 and nominal.sum()<3 and total<4e-5)
    caps=(row['path']=='PROTO5AT_template/Artwork124_black_tread_caps_LOD0'and row['mesh_id']==-6002585271529130594 and len(indices)==556 and nominal.max()<.02 and nominal.sum()<4 and total<3e-5)
    if hand or caps:
        expected='95576d310af1215afa4ed235effc301174efec537c4247aedf2d1cda0161010f'if hand else'3bf7c27db3a5b49c54f853271fd68f161fc0a9006a87c22ba4ace426b88106e0'
        assert hashlib.sha256(indices.astype('<i8').tobytes()).hexdigest()==expected,'Pinned exception source-face membership changed'
    if not(ordinary or hand or caps):raise ValueError('Unapproved real-face neutralization: '+row['path'])
    return dict(kind='pinned_handbrake_micro_bevel'if hand else'pinned_cap_micro_bevel'if caps else'ordinary_genuinely_subpixel',count=len(indices),source_faces=indices.tolist(),area_m2=total,area_percent=100*total/max(float(area[selected].sum()),1e-30),nominal_texel_area_sum=float(nominal.sum()),maximum_nominal_texel_area=float(nominal.max()),expected_shader_selector=0,expected_shader_AO_value=1,exported_selector_and_GPU_check_pending=True)

def raster_triangle(mask,q):
    """Raster actual pixel centres in bounded strips, not full-triangle grids."""
    n=mask.shape[0];lo=np.maximum(np.ceil(q.min(0)-.5).astype(int),0);hi=np.minimum(np.floor(q.max(0)-.5).astype(int),n-1)
    if np.any(hi<lo):return False
    ab=q[1]-q[0];ac=q[2]-q[0];det=ab[0]*ac[1]-ab[1]*ac[0]
    if not np.isfinite(det)or abs(det)<1e-20:raise ValueError('Collapsed real receiver chart reached rasterizer')
    xx=np.arange(lo[0],hi[0]+1,dtype=np.float64)[None,:]+.5-q[0,0];hit_any=False
    for start in range(lo[1],hi[1]+1,64):
        end=min(start+64,hi[1]+1);yy=np.arange(start,end,dtype=np.float64)[:,None]+.5-q[0,1]
        b1=(xx*ac[1]-yy*ac[0])/det;b2=(ab[0]*yy-ab[1]*xx)/det
        hit=(b1>=-1e-8)&(b2>=-1e-8)&(b1+b2<=1+1e-8)
        mask[start:end,lo[0]:hi[0]+1]|=hit;hit_any=hit_any or bool(hit.any())
    return hit_any

def audit_region(name):
    dest=D/name;c=json.loads((dest/'charts.json').read_text(encoding='utf-8'));cfg=c['config'];inv=json.loads((P/'geometry-inventory.json').read_text(encoding='utf-8'))
    assert cfg['inventory_sha256']==sha(P/'geometry-inventory.json'),'Stale chart inventory: '+name
    n=c['width'];assert n==c['height']==cfg['size'];mask=np.zeros((n,n),bool);rows=[];started=time.time()
    for row in c['rows']:
        assert sha(row['chart_file'])==row['chart_sha256'],'Chart payload changed'
        src=np.load(inv['meshes'][str(row['mesh_id'])]['file']);z=np.load(row['chart_file']);faces=src['triangles'];mx=np.asarray(row['matrix']);v=src['vertices']@mx[:3,:3].T+mx[:3,3]
        area=np.linalg.norm(np.cross(v[faces[:,1]]-v[faces[:,0]],v[faces[:,2]]-v[faces[:,0]]),axis=1)*.5
        receiver=z['mask'];material=z['material_mask'];exception=z['exception_mask'];uv=z['corner_uv']
        assert len(receiver)==len(faces)and receiver.dtype==bool and exception.dtype==bool
        assert np.isfinite(uv).all()and np.isfinite(v).all()
        assert not(receiver&exception).any()and not((receiver|exception)&~material).any()
        assert np.array_equal(receiver|exception,material&(area>1e-12)),'Unaccounted real receiver faces: '+row['path']
        assert not exception.any()or np.array_equal(uv[exception],np.zeros_like(uv[exception])),'Neutral exceptions must have zero UV and later selector0'
        selected=np.flatnonzero(receiver);q=uv[receiver].astype(np.float64);a=q[:,1]-q[:,0];b=q[:,2]-q[:,0];ua=abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])*.5
        assert np.isfinite(q).all()and q.min(initial=0)>=0 and q.max(initial=0)<=1
        assert(ua>1e-20).all(),'Unapproved collapsed real receiver'
        density=n*np.sqrt(ua/area[receiver]);missing=[]
        for index,triangle in zip(selected,q*n):
            if not raster_triangle(mask,triangle):missing.append(int(index))
        policy=exception_policy(row,cfg,area,material&(area>1e-12),exception)
        rows.append(dict(renderer=row['path'],renderer_id=row['renderer_id'],mesh_id=row['mesh_id'],density_px_per_m=np.percentile(density,[0,10,50,90,100]).tolist(),area_m2=float(area[material].sum()),charted_area_m2=float(area[receiver].sum()),selected_faces=int(receiver.sum()),true_degenerate_faces=int((material&(area==0)).sum()),positive_below_geometry_epsilon_faces=int((material&(area>0)&(area<=1e-12)).sum()),positive_below_geometry_epsilon_area_m2=float(area[material&(area>0)&(area<=1e-12)].sum()),zero_pixel_centre_faces=len(missing),zero_pixel_centre_area_m2=float(area[missing].sum()),zero_pixel_centre_area_percent=100*float(area[missing].sum())/max(float(area[material].sum()),1e-30),neutral_exception=policy,shared_fixed_reference_lod=row.get('shared_fixed_reference_lod')))
    np.save(dest/'surface_pixel_mask.npy',mask)
    result=dict(status='passed_geometry_density_and_receiver_accounting_requires_actual_bake_filtering_and_visual_review',region=name,charts_sha256=sha(dest/'charts.json'),inventory_sha256=sha(P/'geometry-inventory.json'),surface_pixel_occupancy=float(mask.mean()),chart_bounding_occupancy=c['chart_bounding_occupancy'],surface_area_m2=sum(r['area_m2']for r in rows),charted_area_m2=sum(r['charted_area_m2']for r in rows),neutral_exception_faces=sum(r['neutral_exception']['count']for r in rows),neutral_exception_area_m2=sum(r['neutral_exception']['area_m2']for r in rows),neutral_exception_nominal_texel_area=sum(r['neutral_exception']['nominal_texel_area_sum']for r in rows),zero_pixel_area_m2=sum(r['zero_pixel_centre_area_m2']for r in rows),positive_below_geometry_epsilon_faces=sum(r['positive_below_geometry_epsilon_faces']for r in rows),positive_below_geometry_epsilon_area_m2=sum(r['positive_below_geometry_epsilon_area_m2']for r in rows),geometry_area_epsilon_m2=1e-12,padding=c['padding_texels'],non_equivalent_overlaps=c['non_equivalent_overlaps'],exact_duplicate_pairs=len(c['equivalent_native_duplicate_pairs']),rows=rows,elapsed_seconds=time.time()-started,note='No missing real face silently whitened. Pixel-centre absence is measured, not neutralized; actual Blender coverage and filtered probes determine sampling. Exported selector0/GPU white controls remain required for approved micro exceptions.')
    (dest/'coverage.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(name,'COVERAGE',round(mask.mean(),4),'neutral faces',result['neutral_exception_faces'],'seconds',round(result['elapsed_seconds'],1),flush=True)
    return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--region');args=ap.parse_args();names=[args.region]if args.region else[p.parent.name for p in sorted(D.glob('*/charts.json'))]
    for name in names:audit_region(name)
    completed=[]
    for p in sorted(D.glob('*/coverage.json')):
        j=json.loads(p.read_text(encoding='utf-8'));completed.append({k:v for k,v in j.items()if k!='rows'})
    (D/'coverage-summary.json').write_text(json.dumps(dict(status='region_geometry_coverage_measured',regions=completed),indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
