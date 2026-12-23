"""Stage only refreshed private AO maps/charts onto cp106 geometry bundle."""
from pathlib import Path
import argparse,copy,hashlib,json,shutil,sys,zlib
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools/asset_reader'),str(ROOT/'tools/ao100')]
import UnityPy,native_ao_mesh
from ao_prepare import dilate
from UnityPy.enums import TextureFormat
from UnityPy.export.Texture2DConverter import image_to_texture2d
from UnityPy.helpers.MeshHelper import MeshHandler
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))


def patch_uv2(obj,basis):
    before=obj.read_typetree();h,parts,tri=native_ao_mesh.decode(obj);sources=basis['sources'];nt=basis['triangles'];uv=basis['uv2'];count=len(h.m_Vertices)
    assert np.array_equal(sources[:count],np.arange(count)) and np.array_equal(sources[nt],tri)
    assert np.isfinite(uv).all() and np.isin(uv[:,2],[0,1,2,3]).all()
    if not before['m_VertexData']['m_Channels'][6]['dimension']:
        return native_ao_mesh.apply(obj,before,dict(source_vertex_indices=sources,newtriangles=nt,ao_layer=uv[:,2]),uv[:,:2],obj)
    after=copy.deepcopy(before);channel=before['m_VertexData']['m_Channels'][6]
    assert channel['format']==0 and channel['dimension']==3
    streams=h.get_streams(h.src.m_VertexData.m_Channels,count);raw=bytes(h.src.m_VertexData.m_DataSize);blocks=[]
    for i,s in enumerate(streams):
        if not s.stride:continue
        records=np.frombuffer(raw[s.offset:s.offset+s.stride*count],np.uint8).reshape(count,s.stride)[sources].copy()
        if i==channel['stream']:
            begin=channel['offset'];records[:,begin:begin+12]=np.frombuffer(np.asarray(uv,dtype='<f4').tobytes(),np.uint8).reshape(-1,12)
        encoded=records.tobytes();blocks.append(encoded);blocks.append(bytes((-len(encoded))%16))
    after['m_VertexData']['m_VertexCount']=len(sources);after['m_VertexData']['m_DataSize']=b''.join(blocks)
    if before.get('m_StreamData',{}).get('size',0):after['m_StreamData']=dict(offset=0,size=0,path='')
    wide=bool(before['m_IndexFormat']) or len(sources)>65535;after['m_IndexFormat']=int(wide);after['m_IndexBuffer']=nt.astype('<u4' if wide else '<u2').tobytes();offset=0;face=0
    for sub,p in zip(after['m_SubMeshes'],parts):
        ix=nt[face:face+len(p)].reshape(-1);sub.update(firstByte=offset,indexCount=len(ix),baseVertex=0,firstVertex=int(ix.min()),vertexCount=int(ix.max()-ix.min()+1));offset+=len(ix)*(4 if wide else 2);face+=len(p)
    obj.save_typetree(after)
    return dict(mesh_id=obj.path_id,input_vertices=count,output_vertices=len(sources),new_ao_seam_copies=len(sources)-count)


def sample(im,uv):
    n=len(im);q=uv*n-.5;lo=np.floor(q).astype(int);f=q-lo;x=lo[...,0].clip(0,n-1);y=lo[...,1].clip(0,n-1);xx=(lo[...,0]+1).clip(0,n-1);yy=(lo[...,1]+1).clip(0,n-1)
    return im[y,x]*(1-f[...,0])*(1-f[...,1])+im[y,xx]*f[...,0]*(1-f[...,1])+im[yy,x]*(1-f[...,0])*f[...,1]+im[yy,xx]*f[...,0]*f[...,1]


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--ao',default=str(ROOT/'reference/cp106_artwork/ao'));ap.add_argument('--out',default=str(ROOT/'build_out/artwork106_candidate'));args=ap.parse_args()
    AO=Path(args.ao);inv=load(AO/'inventory.json');specs=load(AO/'regions.json')['regions'];source=Path(inv['bundle']);assert sha(source)==inv['sha256']
    env=UnityPy.load(str(source));objects={o.path_id:o for o in env.objects};before={i:o.get_raw_data() for i,o in objects.items()};original=UnityPy.load(str(source));oldobjects={o.path_id:o for o in original.objects};changed=set();basisrows={};provenance=[];coverageproof=[]
    for spec in specs:
        name=spec['region'];dest=AO/name;charts=load(dest/'charts.json');bake=load(dest/'bake.json');cfg=charts['config']
        expected=hashlib.sha256((json.dumps(charts,sort_keys=True)+json.dumps(inv,sort_keys=True)+'cp106_fixed_refresh/.45/.25/16/32').encode()).hexdigest()
        assert bake['input_sha256']==expected and bake['ao_sha256']==sha(dest/'ao_linear.npy') and bake['coverage_sha256']==sha(dest/'coverage.npy')
        coverage=np.load(dest/'coverage.npy').astype(float);bary=np.array([[1/3,1/3,1/3],[.8,.1,.1],[.1,.8,.1],[.1,.1,.8],[.5,.5,0],[.5,0,.5],[0,.5,.5]])
        for r in charts['rows']:
            z=np.load(r['chart_file']);assert sha(r['chart_file'])==r['chart_sha256']
            if r['new_faces']:
                q=z['corner_uv'][z['new_faces']];uv=np.einsum('bc,fcd->fbd',bary,q);s=sample(coverage,uv)
                coverageproof.append(dict(region=name,renderer=r['path'],faces=len(q),minimum_probe_weight=float(s.min()),mean_probe_weight=float(s.mean()),minimum_centroid_weight=float(s[:,0].min()),density_percentiles=r['new_density_percentiles']))
                assert s[:,0].min()>=.99 and s.mean()>=.999,('New heater bake coverage failed',r['path'],coverageproof[-1])
                basisrows.setdefault(r['mesh_id'],[]).append((r,cfg,z['corner_uv'].copy(),z['new_faces'].copy()))
    meshproof=[];bases={}
    for mid,rows in basisrows.items():
        h,parts,tri=native_ao_mesh.decode(oldobjects[mid]);count=len(h.m_Vertices);old=np.asarray(h.m_UV2,np.float32) if h.m_UV2 else np.zeros((count,3),np.float32);corner=old[tri].copy();newmask=np.zeros(len(tri),bool)
        for r,cfg,cuv,new in rows:
            proposed=np.column_stack((cuv[new].reshape(-1,2),np.full(new.sum()*3,cfg['vertex_layer']))).reshape(-1,3,3)
            if (newmask&new).any():assert np.array_equal(corner[new],proposed)
            corner[new]=proposed;newmask|=new
        sources=list(range(count));uv2=old.tolist();used=set();seen={};nt=[]
        for face,cu in zip(tri,corner):
            target=[]
            for oldix,val in zip(face,cu):
                oldix=int(oldix);key=(oldix,*val.tolist())
                if key not in seen:
                    ix=oldix if oldix not in used else len(sources)
                    if ix==len(sources):sources.append(oldix);uv2.append(val.tolist())
                    else:uv2[ix]=val.tolist()
                    seen[key]=ix;used.add(oldix)
                target.append(seen[key])
            nt.append(target)
        basis=dict(sources=np.array(sources,int),triangles=np.array(nt,int),uv2=np.array(uv2,np.float32),new_faces=newmask)
        f=AO/f'ao_basis_{mid}.npz';np.savez_compressed(f,**basis);bases[mid]=basis;proof=patch_uv2(objects[mid],basis);proof.update(new_faces=int(newmask.sum()),retained_original_face_private_AO_exact=True,basis=str(f));meshproof.append(proof);changed.add(mid)
    textureproof=[]
    for cat in ['engine','hardware']:
        texmeta=inv['textures'][cat];n=texmeta['size'];tile=np.ones((n,n,4),np.float32)
        for lod in range(3):
            name=f'{cat}{lod}';dest=AO/name;charts=load(dest/'charts.json');cfg=charts['config'];oldchart=load(ROOT/f'reference/cp100_geometry_ao/full/{name}/charts.json')
            raw=np.load(ROOT/f'reference/cp100_geometry_ao/full/{name}/ao_linear.npy').copy();fresh=np.load(dest/'ao_linear.npy');cover=np.load(dest/'coverage.npy')
            # Clear the former fixed-chart support, including removed casing UVs.
            im=Image.new('1',(n,n));draw=ImageDraw.Draw(im)
            for r in oldchart['rows']:
                if r['vehicle']!='engine' or r['receiver_mode']!='fixed':continue
                z=np.load(r['chart_file'])
                for q in z['corner_uv'][z['mask']]:draw.polygon([tuple(v) for v in q*n-.5],fill=1)
            clear=dilate(np.asarray(im,bool),8 if cfg['padding']>=12 else 4)
            # Base-level rigid interiors cannot be touched by fixed-chart refresh.
            for r in charts['rows']:
                if r['vehicle']=='engine' and (r['receiver_mode']=='fixed' or r['new_faces']):continue
                z=np.load(r['chart_file']);bary=np.array([[1/3,1/3,1/3],[.8,.1,.1],[.1,.8,.1],[.1,.1,.8],[.5,.5,0],[.5,0,.5],[0,.5,.5]])
                q=np.einsum('bc,fcd->fbd',bary,z['corner_uv'][z['mask']])
                assert sample(clear.astype(float),q).max(initial=0)<.01,('Fixed clear reaches rigid receiver',r['path'])
                assert sample(cover.astype(float),q).max(initial=0)<.01,('Fixed bake reaches rigid receiver',r['path'])
            raw[clear]=1;raw[cover]=fresh[cover];tile[:,:,cfg['component']]=np.flipud(raw)
            np.save(dest/'merged_linear.npy',raw);provenance.append(dict(region=name,fixed_clear_pixels=int(clear.sum()),fresh_coverage_pixels=int(cover.sum()),rigid_base_seven_point_probes_outside_refresh=True))
        image=Image.fromarray(np.rint(tile*255).astype(np.uint8),'RGBA');payload=[];im=image
        while True:
            data,fmt=image_to_texture2d(im,TextureFormat.BC7);assert fmt==TextureFormat.BC7;payload.append(data)
            if im.width==1:break
            a=np.asarray(im,np.float32).reshape(im.height//2,2,im.width//2,2,4).mean((1,3));im=Image.fromarray(np.rint(a).astype(np.uint8),'RGBA')
        tid=texmeta['id'];t=objects[tid].read_typetree();assert t['m_ColorSpace']==0 and t['m_Width']==n and t['m_Height']==n
        t['image data']=b''.join(payload);t['m_CompleteImageSize']=sum(map(len,payload));t['m_StreamData']=dict(offset=0,size=0,path='');t['m_MipCount']=len(payload);objects[tid].save_typetree(t);changed.add(tid);textureproof.append(dict(category=cat,id=tid,size=n,mips=len(payload),linear=True,bytes=sum(map(len,payload))))
        image.save(AO/(cat+'_refreshed_linear_RGB_LODs.png'))
    out=Path(args.out);pack=out/'Wardale 5AT';assert not pack.exists(),'Refuse to overwrite staged candidate';shutil.copytree(source.parent,pack);target=pack/'ccl_bundle';target.write_bytes(next(iter(env.files.values())).save(packer=(67,65)))
    fresh=UnityPy.load(str(target));delivered={o.path_id:o for o in fresh.objects};assert set(delivered)==set(before)
    for i,raw in before.items():
        if i not in changed:assert delivered[i].get_raw_data()==raw,('Unrelated AO-stage object changed',i)
    for mid,basis in bases.items():
        b,bp,bt=native_ao_mesh.decode(oldobjects[mid]);a,ap,at=native_ao_mesh.decode(delivered[mid]);assert np.array_equal(basis['sources'][at],bt)
        for attr in ['m_Vertices','m_Normals','m_Tangents','m_Colors','m_UV0','m_UV1','m_UV3','m_UV4','m_UV5','m_UV6','m_UV7']:
            bv=getattr(b,attr,None);av=getattr(a,attr,None)
            if bv is None or not len(bv):assert av is None or not len(av)
            else:assert np.array_equal(np.asarray(av)[at],np.asarray(bv)[bt]),('Paint/shading changed',mid,attr)
        assert np.array_equal(np.asarray(a.m_UV2),basis['uv2'])
        keep=~basis['new_faces'];assert np.array_equal(np.asarray(a.m_UV2)[at][keep],np.asarray(b.m_UV2)[bt][keep])
    crc=0
    for f in next(iter(fresh.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader') else f.bytes,crc)
    report=dict(status='staged_AO_refresh_requires_exported_GPU_visual_review',baseline=str(source),baseline_sha256=sha(source),candidate=str(target),candidate_sha256=sha(target),candidate_crc=crc,bytes=target.stat().st_size,ao_stage_changed_ids=sorted(changed),all_undeclared_objects_byte_identical=True,geometry_paint_shading_attributes_preserved=True,retained_private_AO_face_coordinates_exact=True,mesh_proofs=meshproof,textures=textureproof,coverage=coverageproof,pixel_refresh=provenance,limits=['Mip filtering necessarily mixes nearby atlas values; full motion/weather/VR/performance acceptance pending','Existing quantified cp100 tiny neutral and partial-edge limitations remain; no new heater face neutralization allowed'])
    (out/'ao-receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ['mesh_proofs','coverage','pixel_refresh']},indent=2))


if __name__=='__main__':main()
