"""Replace or add private UV2 while retaining every other native vertex byte."""
import copy,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ao100'))
import native_ao_mesh as original_helper

decode=original_helper.decode
verify=original_helper.verify

def apply(obj,source_tree,basis,global_uv,source_obj):
    if not source_tree['m_VertexData']['m_Channels'][6]['dimension']:
        return original_helper.apply(obj,source_tree,basis,global_uv,source_obj)
    before=source_tree;after=copy.deepcopy(before);h,parts,tri=decode(source_obj)
    sources=np.asarray(basis['source_vertex_indices'],dtype='i8');nt=np.asarray(basis['newtriangles'],dtype='i8');uv=np.asarray(global_uv,dtype='<f4');layers=np.asarray(basis['ao_layer'],dtype='<f4')
    count=before['m_VertexData']['m_VertexCount'];assert np.array_equal(sources[:count],np.arange(count))
    assert np.array_equal(sources[nt],tri)and len(uv)==len(sources)and uv.shape[1]==2
    assert np.isfinite(uv).all()and uv.min(initial=0)>=0 and uv.max(initial=0)<=1
    assert np.isin(layers,[0,1,2,3]).all()
    ch=before['m_VertexData']['m_Channels'][6];assert ch['format']==0 and ch['dimension']==3
    mesh=source_obj.read();streams=h.get_streams(mesh.m_VertexData.m_Channels,count);raw=bytes(h.src.m_VertexData.m_DataSize);blocks=[];streamproof=[];values=np.column_stack((uv,layers)).astype('<f4').view('u1').reshape(-1,12)
    for index,stream in enumerate(streams):
        if not stream.stride:continue
        data=np.frombuffer(raw[stream.offset:stream.offset+stream.stride*count],dtype='u1').reshape(count,stream.stride);new=data[sources].copy()
        if index==ch['stream']:
            offset=ch['offset'];new[:,offset:offset+12]=values
            keep=np.ones(stream.stride,bool);keep[offset:offset+12]=False;assert np.array_equal(new[:count,keep],data[:,keep])
        else:assert np.array_equal(new[:count],data)
        encoded=new.tobytes();blocks.append(encoded);blocks.append(bytes((-len(encoded))%16));streamproof.append(dict(stream=index,stride=stream.stride,non_AO_native_record_bytes_exact=True))
    after['m_VertexData'].update(m_VertexCount=len(sources),m_DataSize=b''.join(blocks));after['m_StreamData']=dict(offset=0,size=0,path='')
    index32=bool(before['m_IndexFormat'])or len(sources)>65535;after['m_IndexFormat']=int(index32);after['m_IndexBuffer']=nt.astype('<u4'if index32 else'<u2').tobytes();item=4 if index32 else 2;first=0;cursor=0
    for sub,part in zip(after['m_SubMeshes'],parts):
        p=nt[cursor:cursor+len(part)].reshape(-1);sub.update(firstByte=first,indexCount=len(p),baseVertex=0,firstVertex=int(p.min()),vertexCount=int(p.max()-p.min()+1));first+=len(p)*item;cursor+=len(part)
    assert cursor==len(tri)
    obj.save_typetree(after)
    return dict(mesh_id=obj.path_id,mesh_name=before['m_Name'],input_vertices=count,output_vertices=len(sources),chart_seam_vertex_copies=len(sources)-count,triangles=len(tri),uv_channel=2,replaced_existing_private_UV2=True,all_non_AO_vertex_record_bytes_preserved=True,all_triangle_corner_source_indices_exact=True,streams=streamproof,source_streamed=bool(before.get('m_StreamData',{}).get('size',0)))
