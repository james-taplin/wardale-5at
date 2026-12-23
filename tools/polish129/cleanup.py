"""Narrow CP128 cleanup pilot; fresh output only, not a final polished release."""
from capture_baseline import R,B,PIN,OUT
import sys,copy,json,hashlib,shutil
import numpy as np
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert sha(B)==PIN
    out=R/'build_out/polish129_cleanup_pilot';assert not out.exists()
    e=UnityPy.load(str(B));o={x.path_id:x for x in e.objects}
    before={i:hashlib.sha256(x.get_raw_data()).hexdigest() for i,x in o.items()}
    baseline=json.loads((OUT/'baseline.json').read_text());changed=[];receipts=[]
    targets={-5325784660381135793:432,2310144441816542168:216,-8063670977692652990:0,-7045719537703706125:0,-1952564582799600429:0}
    for mid,expected in targets.items():
        obj=o[mid];v=obj.read_typetree();after=copy.deepcopy(v);h=MeshHandler(obj.read());h.process()
        xyz=np.asarray(h.m_Vertices,dtype='f8')[:,:3];norm=np.asarray(h.m_Normals,dtype='f8')[:,:3]
        parts=[np.asarray(q,dtype='i8').reshape(-1,3) for q in h.get_triangles()];f=np.concatenate(parts)
        cross=np.cross(xyz[f[:,1]]-xyz[f[:,0]],xyz[f[:,2]]-xyz[f[:,0]])
        zero=np.flatnonzero(np.linalg.norm(norm,axis=1)<1e-10);assert len(zero)==expected
        removed=0
        if expected:
            # These are split corner records. Use their actual incident winding,
            # leaving all already-valid authored normals byte-exact.
            replacement=np.zeros_like(norm)
            for corner in range(3):np.add.at(replacement,f[:,corner],cross)
            length=np.linalg.norm(replacement[zero],axis=1);assert np.all(length>1e-12)
            replacement=replacement[zero]/length[:,None]
            ch=v['m_VertexData']['m_Channels'][1];assert ch['format']==0 and ch['dimension']==3
            streams=h.get_streams(h.src.m_VertexData.m_Channels,len(xyz));s=streams[ch['stream']]
            raw=bytearray(h.src.m_VertexData.m_DataSize)
            for i,n in zip(zero,replacement):
                offset=s.offset+int(i)*s.stride+ch['offset'];raw[offset:offset+12]=np.asarray(n,dtype='<f4').tobytes()
            after['m_VertexData']['m_DataSize']=bytes(raw)
        else:
            # Remove only exact zero-area triangles; retain valid microfaces.
            fixed=[];first=0;item=4 if v['m_IndexFormat'] else 2
            for sub,p in zip(after['m_SubMeshes'],parts):
                c=np.cross(xyz[p[:,1]]-xyz[p[:,0]],xyz[p[:,2]]-xyz[p[:,0]])
                keep=np.any(c!=0,axis=1);removed+=int((~keep).sum());q=p[keep];fixed.append(q)
                sub.update(firstByte=first,indexCount=q.size,baseVertex=0,firstVertex=int(q.min()),vertexCount=int(q.max()-q.min()+1));first+=q.size*item
            assert removed==2
            after['m_IndexBuffer']=np.concatenate(fixed).astype('<u4' if item==4 else '<u2').tobytes()
        obj.save_typetree(after);changed.append(mid)
        receipts.append(dict(id=mid,name=v['m_Name'],zero_normals_fixed=len(zero),collapsed_triangles_removed=removed,positions_UV0_UV2_tangents_unchanged=True))
    package=out/'Wardale 5AT';shutil.copytree(B.parent,package)
    dest=package/'ccl_bundle';dest.write_bytes(next(iter(e.files.values())).save(packer=(67,65)))
    check=UnityPy.load(str(dest));co={x.path_id:x for x in check.objects};assert set(co)==set(o)
    for i,x in co.items():
        if i not in changed:assert hashlib.sha256(x.get_raw_data()).hexdigest()==before[i],i
    for mid in changed:
        h=MeshHandler(co[mid].read());h.process();n=np.asarray(h.m_Normals);assert np.all(np.linalg.norm(n,axis=1)>1e-10)
        z=np.asarray(h.m_Vertices,dtype='f8');f=np.concatenate([np.asarray(q).reshape(-1,3) for q in h.get_triangles()]);assert np.all(np.any(np.cross(z[f[:,1]]-z[f[:,0]],z[f[:,2]]-z[f[:,0]])!=0,axis=1))
    report=dict(status='cleanup pilot; native visual validation and affected AO rebake pending',source=str(B),source_sha256=PIN,candidate=str(dest),sha256=sha(dest),changes=receipts,all_other_objects_byte_exact=True,protected_transforms_controls_colliders_materials_textures_shaders_animations_bindings_byte_exact=True,delta=dict(triangles=-6,renderers=0,materials=0,vertex_buffer_bytes=0,texture_bytes=0),not_completed=['colour skin overlap resolution','I01-I18 and E02-E06','fresh AO for repaired heater normals','native before-after review','live acceptance'])
    (out/'receipt.json').write_text(json.dumps(report,indent=2));assert sha(B)==PIN;print(json.dumps(report,indent=2))
if __name__=='__main__':main()
