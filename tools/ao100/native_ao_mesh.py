"""Add UV channel2 atlas coordinates without changing native surfaces or paint.

All existing vertex attributes are copied byte-for-byte, including necessary
chart-seam copies. Shader normals/tangents are not recalculated. The new UV's
third coordinate marks owned baked geometry; stock meshes default to zero.
"""
import copy,hashlib
import numpy as np
from UnityPy.helpers.MeshHelper import MeshHandler

def digest(data):return hashlib.sha256(data).hexdigest()
def decode(obj):
    h=MeshHandler(obj.read());h.process()
    parts=[np.asarray(p,dtype=np.int64).reshape(-1,3) for p in h.get_triangles()]
    return h,parts,np.concatenate(parts)

def apply(obj,source_tree,basis,global_uv,source_obj=None):
    before=source_tree;after=copy.deepcopy(before)
    # UnityPy stages writes in ObjectReader.data; read() still decodes its
    # original reader. A cloned destination therefore must decode the explicit
    # original source, not its arbitrary serialization template.
    source_obj=source_obj if source_obj is not None else obj
    h,parts,tri=decode(source_obj)
    oldcount=before['m_VertexData']['m_VertexCount']
    sources=np.asarray(basis['source_vertex_indices'],dtype=np.int64)
    nt=np.asarray(basis['newtriangles'],dtype=np.int64).reshape(-1,3)
    uv=np.asarray(global_uv,dtype='<f4')
    if len(sources)<oldcount or not np.array_equal(sources[:oldcount],np.arange(oldcount)):
        raise ValueError('Retain the original vertex slots before adding chart copies')
    if nt.shape!=tri.shape or uv.shape!=(len(sources),2):raise ValueError('AO basis shape differs '+str(before['m_Name'])+' native triangles '+str(tri.shape)+' proposed '+str(nt.shape)+' uv '+str(uv.shape)+' source slots '+str(len(sources)))
    if not np.isfinite(uv).all() or uv.min(initial=0)<0 or uv.max(initial=0)>1:raise ValueError('Invalid atlas coordinates')
    if sources.min(initial=0)<0 or sources.max(initial=0)>=oldcount or nt.max(initial=0)>=len(sources):raise ValueError('Invalid chart index')
    if not np.array_equal(sources[nt],tri):raise ValueError('AO charts changed native triangle corner ownership')
    vd=before['m_VertexData'];channels=vd['m_Channels']
    if len(channels)<=6 or channels[6]['dimension']:raise ValueError('UV channel2 already occupied')
    if before.get('m_MeshCompression',0):raise ValueError('Unmeasured compressed Mesh')
    source_stream=before.get('m_StreamData',{})
    if any(s['topology']!=0 or s.get('baseVertex',0) for s in before['m_SubMeshes']):raise ValueError('Unsupported submesh topology')
    mesh=source_obj.read();streams=h.get_streams(mesh.m_VertexData.m_Channels,oldcount)
    raw=bytes(h.src.m_VertexData.m_DataSize);blocks=[];newstream=0;stream_proofs=[]
    if source_stream.get('size',0):
        if vd['m_DataSize'] or len(raw)!=source_stream['size']:raise ValueError('Unmeasured streamed vertex byte range')
        after['m_StreamData']=dict(offset=0,size=0,path='')
    elif raw!=bytes(vd['m_DataSize']):raise ValueError('Inline source vertex bytes differ')
    for i,stream in enumerate(streams):
        if not stream.stride:continue
        if i!=newstream:raise ValueError('Sparse native streams require explicit support')
        data=np.frombuffer(raw[stream.offset:stream.offset+stream.stride*oldcount],dtype=np.uint8).reshape(oldcount,stream.stride)
        encoded=data[sources].copy().tobytes();blocks.append(encoded)
        if len(encoded)%16:blocks.append(bytes((-len(encoded))%16))
        stream_proofs.append(dict(stream=i,stride=stream.stride,all_original_record_bytes_preserved=True));newstream=i+1
    if newstream>=4:raise ValueError('No free native vertex stream for AO')
    layers=np.asarray(basis['ao_layer'],dtype=np.float32) if 'ao_layer' in basis else np.ones(len(sources),dtype=np.float32)
    if layers.shape!=(len(sources),) or not np.isin(layers,[0,1,2,3]).all():raise ValueError('Invalid private LOD channel selector')
    ao=np.column_stack((uv,layers)).astype('<f4')
    encoded=ao.tobytes();blocks.append(encoded)
    if len(encoded)%16:blocks.append(bytes((-len(encoded))%16))
    after['m_VertexData']['m_VertexCount']=len(sources)
    after['m_VertexData']['m_Channels'][6]=dict(stream=newstream,offset=0,format=0,dimension=3)
    after['m_VertexData']['m_DataSize']=b''.join(blocks)
    index32=bool(before['m_IndexFormat']) or len(sources)>65535;itemsize=4 if index32 else 2
    after['m_IndexFormat']=int(index32);after['m_IndexBuffer']=nt.astype('<u4' if index32 else '<u2').tobytes()
    first=0;triangle=0
    for sub,part in zip(after['m_SubMeshes'],parts):
        segment=nt[triangle:triangle+len(part)].reshape(-1)
        sub.update(firstByte=first,indexCount=len(segment),baseVertex=0,
                   firstVertex=int(segment.min(initial=len(sources))),vertexCount=int(segment.max(initial=0))-int(segment.min(initial=len(sources)))+1)
        first+=len(segment)*itemsize;triangle+=len(part)
    if triangle!=len(tri):raise ValueError('Native material ownership changed')
    allowed={'m_VertexData','m_IndexBuffer','m_IndexFormat','m_SubMeshes'}
    if source_stream.get('size',0):allowed.add('m_StreamData')
    if any(before[k]!=after[k] for k in before if k not in allowed):raise ValueError('Unrelated Mesh field changed')
    obj.save_typetree(after)
    return dict(mesh_id=obj.path_id,mesh_name=before['m_Name'],input_vertices=oldcount,output_vertices=len(sources),
                chart_seam_vertex_copies=len(sources)-oldcount,triangles=len(tri),uv_channel=2,
                all_original_vertex_record_bytes_preserved=True,all_triangle_corner_source_indices_exact=True,streams=stream_proofs,
                source_streamed=bool(source_stream.get('size',0)),source_vertex_buffer_bytes=len(raw),source_vertex_buffer_sha256=digest(raw),streamed_source_inlined_without_vertex_change=bool(source_stream.get('size',0)))

def verify(original,delivered,basis,expected_uv,proof):
    b,bparts,bt=decode(original);a,aparts,at=decode(delivered)
    if [len(p) for p in bparts]!=[len(p) for p in aparts]:raise ValueError('Persisted submesh material ownership differs')
    checked=[]
    for name in ['m_Vertices','m_Normals','m_Tangents','m_Colors']+['m_UV'+str(i) for i in range(8) if i!=2]:
        bv=getattr(b,name,None);av=getattr(a,name,None)
        if bv is None or len(bv)==0:
            if av is not None and len(av):raise ValueError('Unexpected old attribute '+name)
            continue
        if av is None or not np.array_equal(np.asarray(av)[at],np.asarray(bv)[bt]):raise ValueError('Persisted native attribute changed: '+name)
        checked.append(name)
    actual=np.asarray(a.m_UV2)
    layers=basis['ao_layer'] if 'ao_layer' in basis else np.ones(len(expected_uv),dtype=np.float32)
    expected=np.column_stack((expected_uv,layers)).astype(np.float32)
    if actual.shape!=expected.shape or not np.array_equal(actual,expected):raise ValueError('Persisted private AO coordinates differ')
    if not np.array_equal(at,np.asarray(basis['newtriangles'])):raise ValueError('Persisted chart triangle order differs')
    proof.update(persisted_geometry_paint_and_shading_attributes_exact=True,verified_original_attributes=checked,
                 persisted_ao_uv_exact=True,output_raw_sha256=digest(delivered.get_raw_data()))
    return proof
