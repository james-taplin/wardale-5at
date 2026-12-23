"""Preserve retained private AO charts; allocate only cp106's new surface charts.

No production or installed files are modified. Each category/LOD allocation
uses conservative padded rectangles in demonstrably vacant atlas space.
"""
from pathlib import Path
import argparse, hashlib, json, sys, math
import numpy as np
from PIL import Image, ImageDraw
import xatlas

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/asset_reader'))
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(p, v): Path(p).write_text(json.dumps(v, indent=2) + '\n')


def dilate(mask, radius):
    """Square boolean dilation with bounded NumPy prefix sums; no new dependency."""
    if radius == 0:return mask.copy()
    width=2*radius+1
    horizontal=np.pad(mask,((0,0),(radius,radius))).cumsum(1,dtype=np.uint32)
    horizontal=np.pad(horizontal,((0,0),(1,0)))
    horizontal=(horizontal[:,width:]-horizontal[:,:-width])>0
    vertical=np.pad(horizontal,((radius,radius),(0,0))).cumsum(0,dtype=np.uint32)
    vertical=np.pad(vertical,((1,0),(0,0)))
    return (vertical[width:]-vertical[:-width])>0


def raster(uv, n):
    im = Image.new('1', (n, n)); draw = ImageDraw.Draw(im)
    for tri in uv:
        draw.polygon([tuple(q) for q in (tri * n - .5)], fill=1)
    return np.asarray(im, bool).copy()


def free_rectangle(occupied, w, h):
    """Deterministic 4-pixel aligned first-fit; no density-lowering retries."""
    n = len(occupied); cells = occupied.reshape(n//4, 4, n//4, 4).any((1, 3))
    wi, hi = math.ceil(w/4), math.ceil(h/4)
    if hi > len(cells) or wi > len(cells): return None
    summed = np.pad(cells.astype(np.int32), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    count = summed[hi:, wi:] - summed[:-hi, wi:] - summed[hi:, :-wi] + summed[:-hi, :-wi]
    good = np.argwhere(count == 0)
    if not len(good): return None
    y, x = good[0]; return int(x*4), int(y*4), wi*4, hi*4


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bundle', required=True)
    ap.add_argument('--geometry', required=True, help='Artwork106 support mesh metadata JSON')
    ap.add_argument('--out', default=str(ROOT / 'reference/cp106_artwork/ao'))
    args = ap.parse_args(); out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    geom = load(args.geometry)
    assert geom['baseline_sha256'] == 'f68bee6b69e6e79513b8b0b524293a8fed92c63349033e20aa2eedab587efa08'
    bundle = Path(args.bundle); env = UnityPy.load(str(bundle)); objects = {o.path_id:o for o in env.objects}; cache = {}
    def tree(i):
        if i not in cache: cache[i] = objects[i].read_typetree()
        return cache[i]
    gos = {i:tree(i) for i, o in objects.items() if o.type.name == 'GameObject'}
    transforms = {i:tree(i) for i, o in objects.items() if o.type.name == 'Transform'}
    bygo = {v['m_GameObject']['m_PathID']:i for i,v in transforms.items()}
    def parent(g):
        f = transforms[bygo[g]]['m_Father']['m_PathID']
        return transforms[f]['m_GameObject']['m_PathID'] if f else 0
    def path(g): return (path(parent(g))+'/' if parent(g) else '') + gos[g]['m_Name']
    def active(g): return bool(gos[g]['m_IsActive']) and (active(parent(g)) if parent(g) else True)
    matrixcache = {}
    def matrix(g):
        if g in matrixcache:return matrixcache[g]
        t=transforms[bygo[g]]; q=t['m_LocalRotation']; x,y,z,w=[q[k] for k in 'xyzw']
        m=np.eye(4);m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])@np.diag([t['m_LocalScale'][k] for k in 'xyz']);m[:3,3]=[t['m_LocalPosition'][k] for k in 'xyz']
        matrixcache[g]=matrix(parent(g))@m if parent(g) else m; return matrixcache[g]
    materialcats={}; textures={}
    for i,o in objects.items():
        if o.type.name!='Material':continue
        props=dict(tree(i)['m_SavedProperties']['m_TexEnvs']);tex=props.get('_GeometryAOMap',{}).get('m_Texture',{}).get('m_PathID',0)
        if not tex:continue
        name=tree(tex)['m_Name'];cat=next((c for c in ['engine','hardware','cab','tender'] if name=='5AT_geometry_AO_'+c+'_linear_G_R_B_LODs'),None)
        if cat:
            textures[cat]=dict(id=tex,name=name,size=tree(tex)['m_Width'])
            materialname=tree(i)['m_Name'].lower();floats=dict(tree(i)['m_SavedProperties']['m_Floats'])
            excluded=materialname=='water' or any(k in materialname for k in ['label','lens','glass','light','glow','dial','scale','water_column','water_scale','infoplate','plate_text'])
            if not excluded and floats.get('_Mode',0)==0:materialcats[i]=cat
    assert set(textures)=={'engine','hardware','cab','tender'}
    filters={tree(i)['m_GameObject']['m_PathID']:i for i,o in objects.items() if o.type.name=='MeshFilter'}
    lods={}
    for i,o in objects.items():
        if o.type.name!='LODGroup':continue
        for li,l in enumerate(tree(i)['m_LODs']):
            for p in l.get('renderers',l.get('m_Renderers',[])):lods.setdefault(p.get('renderer',p)['m_PathID'],set()).add(li)
    oldinv=load(ROOT/'reference/cp100_geometry_ao/geometry-inventory.json');oldrows={r['renderer_id']:r for r in oldinv['renderers']}
    metameshes={int(m['source_mesh_id']):m for m in geom['meshes']}
    rows=[];meshdata={};meshinfo={}; unknown=[]
    for i,o in objects.items():
        if o.type.name!='MeshRenderer':continue
        t=tree(i);g=t['m_GameObject']['m_PathID'];p=path(g)
        if g not in filters or not active(g) or '/[interior LOD]/' in p:continue
        if p.split('/')[0] not in ['PROTO5AT_template','PROTO5AT_tender_template','PROTO5AT_interior','PROTO5AT_interactables','PROTO5AT_tender_interactables']:continue
        if any(k in p for k in ['[car plate anchor','[coupler_rig','5AT lighting','5AT intact glass']):continue
        mats=[x['m_PathID'] for x in t['m_Materials']];eligible=[m in materialcats for m in mats]
        if not any(eligible):continue
        mfid=filters[g];ptr=tree(mfid)['m_Mesh'];mid=ptr['m_PathID'];assert not ptr['m_FileID']
        levels=sorted(lods.get(i,set())) or ([2] if '/Visual LOD2' in p else [1] if '/Visual LOD1' in p else [0,1,2])
        if i in oldrows:
            # cp102 deliberately moved the brake control and made the pedal's
            # material private. Legacy context classification remains valid;
            # actual transforms/material bindings always come from this bundle.
            r=dict(oldrows[i]);assert r['lod_levels']==levels
        else:
            # New fixed heater brackets are the only new receiver class expected.
            assert 'Artwork106' in p and 'heater' in p.lower(),('Unclassified AO receiver',p)
            mode='rigid' if len(levels)>1 else 'fixed';group='engine_fixed'+('/LOD_shared_stable_subset' if len(levels)>1 else '')
            r=dict(vehicle='engine',domain='engine',bake_mode='fixed',rigid_group='engine_fixed',receiver_group=group,receiver_mode=mode)
            unknown.append(p)
        r.update(renderer_id=i,go=g,path=p,mesh_id=mid,mesh_filter_id=mfid,mesh=tree(mid)['m_Name'],materials=mats,matrix=matrix(g).tolist(),lod=min(levels),lod_levels=levels,submesh_eligible=eligible,material_categories=[materialcats.get(m) for m in mats])
        if mid not in meshdata:
            h=MeshHandler(objects[mid].read());h.process();parts=[np.asarray(a,np.int64).reshape(-1,3) for a in h.get_triangles()];v=np.asarray(h.m_Vertices,np.float32)[:,:3];tri=np.concatenate(parts)
            uv2=np.asarray(h.m_UV2,np.float32) if h.m_UV2 else np.zeros((len(v),3),np.float32)
            assert uv2.shape==(len(v),3) and np.isfinite(uv2).all()
            new=np.zeros(len(tri),bool);off=0
            meta=metameshes.get(mid)
            if meta:
                assert len(meta['submeshes'])==len(parts)
                for sub,part in zip(meta['submeshes'],parts):
                    indices=np.asarray(sub['indices'],np.int64).reshape(-1,3);assert np.array_equal(indices,part)
                    new[np.asarray(sub['new_heater_faces'],int)+off]=True;off+=len(part)
            elif 'Artwork106' in p and 'heater' in p.lower():new[:]=True
            d=dict(vertices=v,normals=np.asarray(h.m_Normals,np.float32)[:,:3],triangles=tri,counts=np.array([len(a) for a in parts]),uv2=uv2,new_faces=new)
            f=out/'meshes'/f'{mid}.npz';f.parent.mkdir(exist_ok=True);np.savez_compressed(f,**d);meshdata[mid]=d;meshinfo[str(mid)]=dict(file=str(f),sha256=sha(f),raw_sha256=hashlib.sha256(objects[mid].get_raw_data()).hexdigest())
        rows.append(r)
    changed_bounds=[]
    for r in rows:
        d=meshdata[r['mesh_id']];meta=metameshes.get(r['mesh_id']);indices=[]
        if meta:indices=list(meta.get('changed_vertex_indices',[]))
        if d['new_faces'].any():indices.extend(d['triangles'][d['new_faces']].reshape(-1).tolist())
        if not indices:continue
        mx=np.asarray(r['matrix']);v=d['vertices'][np.unique(indices)]@mx[:3,:3].T+mx[:3,3]
        changed_bounds.append((v.min(0),v.max(0),r['path']))
    gap_proof=[]
    for cat in ['cab','tender']:
        if cat=='tender':
            # Each car's prefab is stored around its own origin. More importantly,
            # the established AO contract deliberately excludes inter-car shadows:
            # a changing tender articulation must not freeze a loco shadow onto it.
            # Comparing these unrelated prefab-local AABBs is not a distance proof.
            gap_proof.append(dict(category=cat,unchanged_map_justified=True,
                independent_vehicle_bake=True,inter_vehicle_occlusion_excluded=True))
            continue
        distances=[]
        for r in rows:
            if cat not in r['material_categories']:continue
            d=meshdata[r['mesh_id']];mask=np.repeat([c==cat and ok for c,ok in zip(r['material_categories'],r['submesh_eligible'])],d['counts'])
            if not mask.any():continue
            mx=np.asarray(r['matrix']);v=d['vertices'][np.unique(d['triangles'][mask])]@mx[:3,:3].T+mx[:3,3];low,high=v.min(0),v.max(0)
            for a,b,p in changed_bounds:
                distance=float(np.linalg.norm(np.maximum(np.maximum(a-high,low-b),0)))
                distances.append((distance,r['path'],p))
        if distances:
            distance,receiver,change=min(distances)
            assert distance>.45,('Untouched AO domain within changed occluder radius; expand bake scope',cat,distance,receiver,change)
            gap_proof.append(dict(category=cat,minimum_conservative_bounds_distance_m=distance,AO_fixed_radius_m=.45,nearest_receiver=receiver,nearest_changed_surface=change,unchanged_map_justified=True))
    inv=dict(bundle=str(bundle),sha256=sha(bundle),geometry_metadata=str(Path(args.geometry)),geometry_metadata_sha256=sha(args.geometry),renderers=rows,meshes=meshinfo,textures=textures,new_renderer_paths=unknown,untouched_domain_gap_proofs=gap_proof)
    regions=[]
    for cat in ['engine','hardware']:
      n=textures[cat]['size'];padding=12 if cat=='engine' else 8;ppu=90 if cat=='engine' else 180
      for lod in range(3):
        layer=lod+1;region=f'{cat}{lod}';dest=out/region;dest.mkdir(exist_ok=True); records=[];occupied_uv=[];targets=[]
        for r in rows:
            d=meshdata[r['mesh_id']];tri=d['triangles'];uv=d['uv2'][tri];mask=np.repeat([c==cat and ok for c,ok in zip(r['material_categories'],r['submesh_eligible'])],d['counts'])
            if not mask.any():continue
            owned=mask&(uv[:,:,2]==layer).all(1)&~d['new_faces']
            if owned.any():occupied_uv.extend(uv[owned,:,:2])
            new=mask&d['new_faces'] if r['lod']==lod else np.zeros(len(tri),bool)
            if new.any():targets.append((r,new))
        occupied=raster(np.asarray(occupied_uv),n) if occupied_uv else np.zeros((n,n),bool)
        # Existing source chart padding is protected independently from new padding.
        occupied=dilate(occupied,padding)
        placements=[];newcoords={}
        if targets:
            atlas=xatlas.Atlas();guides=[]
            for r,new in targets:
                d=meshdata[r['mesh_id']];mx=np.asarray(r['matrix']);v=d['vertices']@mx[:3,:3].T+mx[:3,3];tri=d['triangles'][new]
                _,ix,invmap=np.unique(v,axis=0,return_index=True,return_inverse=True);v=v[ix];gt=invmap[tri]
                assert not ((gt[:,0]==gt[:,1])|(gt[:,0]==gt[:,2])|(gt[:,1]==gt[:,2])).any()
                centre=(v.min(0)+v.max(0))*.5;atlas.add_mesh((v-centre).astype(np.float32),gt.astype(np.uint32));guides.append(gt)
            co=xatlas.ChartOptions();co.max_iterations=2;po=xatlas.PackOptions();po.resolution=n;po.texels_per_unit=ppu;po.padding=padding;po.bilinear=True;po.blockAlign=True;atlas.generate(chart_options=co,pack_options=po)
            work=[]
            for k,(r,new) in enumerate(targets):
                mapping,indices,coords=atlas[k];indices=np.asarray(indices);coords=np.asarray(coords)*np.array([atlas.width,atlas.height]);assert np.array_equal(np.asarray(mapping)[indices],guides[k]);corners=coords[indices];newcoords[r['renderer_id']]=np.zeros_like(corners)
                for j in range(atlas.get_mesh_chart_count(k)):
                    fi=np.asarray(atlas.get_mesh_chart(k,j).faces,int);q=corners[fi];low=np.floor(q.min((0,1)));high=np.ceil(q.max((0,1)));wh=np.maximum(high-low,1).astype(int)+2*padding+2
                    work.append((int(wh[0]*wh[1]),k,j,fi,q,low,wh))
            for _,k,j,fi,q,low,wh in sorted(work,key=lambda a:a[0],reverse=True):
                fit=free_rectangle(occupied,int(wh[0]),int(wh[1]))
                if fit is None:
                    dump(dest/'FAILED.json',dict(region=region,reason='No vacant padded rectangle at established density; diagnose locally, no global repack',chart=j,requested_pixels=wh.tolist(),nominal_ppu=ppu));raise ValueError('New chart cannot fit '+region)
                x,y,w,h=fit;occupied[y:y+h,x:x+w]=True;r=targets[k][0];newcoords[r['renderer_id']][fi]=(q-low+np.array([x+padding+1,y+padding+1]))/n
                placements.append(dict(renderer=r['path'],chart=j,faces=len(fi),rectangle=[x,y,w,h]))
        for r in rows:
            d=meshdata[r['mesh_id']];tri=d['triangles'];uv=d['uv2'][tri];cuv=uv[:,:,:2].copy();mask=np.repeat([c==cat and ok for c,ok in zip(r['material_categories'],r['submesh_eligible'])],d['counts']);new=mask&d['new_faces']&(r['lod']==lod)
            if new.any():cuv[new]=newcoords[r['renderer_id']]
            owned=mask&((uv[:,:,2]==layer).all(1)|new)
            if not owned.any():continue
            area_v=d['vertices']@np.asarray(r['matrix'])[:3,:3].T+np.asarray(r['matrix'])[:3,3];area=np.linalg.norm(np.cross(area_v[tri[:,1]]-area_v[tri[:,0]],area_v[tri[:,2]]-area_v[tri[:,0]]),axis=1)*.5
            owned &= area>1e-12
            if new.any():
            q=cuv[new];ab=q[:,1]-q[:,0];ac=q[:,2]-q[:,0]
            ua=np.abs(ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0])*.5
            density=n*np.sqrt(ua/area[new]);assert np.isfinite(q).all() and q.min()>=0 and q.max()<=1
                assert ua.min()>1e-16 and np.percentile(density,10)>=25,('Collapsed new chart',r['path'])
            f=dest/f"{r['renderer_id']}.npz";np.savez_compressed(f,mask=owned,corner_uv=cuv,new_faces=new)
            row=dict(r);row.update(chart_file=str(f),chart_sha256=sha(f),selected_faces=int(owned.sum()),new_faces=int(new.sum()),new_density_percentiles=np.percentile(density,[0,10,50,90,100]).tolist() if new.any() else None);records.append(row)
        cfg=dict(category=cat,lod=lod,size=n,component={0:1,1:0,2:2}[lod],vertex_layer=layer,padding=padding,ppu=ppu)
        report=dict(region=region,config=cfg,rows=records,new_chart_placements=placements,retained_private_charts_unchanged=True,packing='Conservative padded rect allocation; all previous surface samples excluded')
        dump(dest/'charts.json',report);regions.append(dict(region=region,config=cfg,charts_sha256=sha(dest/'charts.json')))
        print(region,'charts',len(placements),'receivers',len(records),flush=True)
    dump(out/'inventory.json',inv);dump(out/'regions.json',dict(regions=regions,inventory_sha256=sha(out/'inventory.json')))


if __name__=='__main__':main()
