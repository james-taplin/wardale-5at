"""One left water-gauge plumbing pilot; explicit neutral AO until a fresh bake.

Append only to the existing fixed gland visual mesh. Preserve every old vertex
record, face, material, renderer and native behaviour object. No new runtime code.
"""
from capture_baseline import R,OUT
import json,copy,hashlib,shutil,zlib
import numpy as np
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
MID=-255604021100694185
def geometry():
    vertices=[];normals=[];triangles=[];features=[]
    def tube(label,a,b,r,segments=16):
        a=np.array(a,float);b=np.array(b,float);axis=b-a;axis/=np.linalg.norm(axis)
        u=np.cross(axis,[0,0,1] if abs(axis[2])<.9 else [0,1,0]);u/=np.linalg.norm(u);v=np.cross(axis,u)
        start=len(triangles)
        def face(points,ns):
            k=len(vertices);vertices.extend(points);normals.extend(ns)
            for j in range(1,len(points)-1):
                q=[k,k+j,k+j+1]
                if np.dot(np.cross(np.array(points[j])-points[0],np.array(points[j+1])-points[0]),np.mean(ns,axis=0))<0:q.reverse()
                triangles.append(q)
        rings=[]
        for i in range(segments):
            aa=2*np.pi*i/segments;bb=2*np.pi*(i+1)/segments;n0=u*np.cos(aa)+v*np.sin(aa);n1=u*np.cos(bb)+v*np.sin(bb)
            face([a+r*n0,b+r*n0,b+r*n1,a+r*n1],[n0,n0,n1,n1])
            face([a,a+r*n1,a+r*n0],[-axis]*3);face([b,b+r*n0,b+r*n1],[axis]*3)
        features.append(dict(name=label,start_triangle=start,triangles=len(triangles)-start))
    # Local gland basis is axis-aligned world metres: origin (-.33,2.52,-2.782).
    for label,y in [('upper steam',.46),('lower water',-.02)]:
        tube(label+' side connection',(-.025,y,-.009),(-.081,y,-.009),.016 if y<0 else .011)
        tube(label+' hex union',(-.048,y,-.009),(-.067,y,-.009),.020,6)
        tube(label+' rear connection',(-.081,y,-.009),(-.081,y,.092),.011)
        tube(label+' penetration seating',(-.081,y,.052),(-.081,y,.062),.023)
    # Lower body is a single water/drain tee. Do not stack a second body and
    # almost-coincident union on the lower water leg.
    tube('drain descent',(-.081,-.020,-.009),(-.081,-1.20,-.009),.008,12)
    # Fixed collars and stand-offs; the pipe continues through a sleeved floor entry.
    for y in [-.22,-.87]:
        tube('drain support collar',(-.081,y-.009,-.009),(-.081,y+.009,-.009),.012,12)
        tube('drain support stand-off',(-.081,y,0),(-.081,y,.062),.006,12)
        tube('support seating',(-.081,y,.052),(-.081,y,.062),.015,12)
    tube('floor penetration sleeve',(-.081,-1.15,-.009),(-.081,-1.10,-.009),.014,12)
    return np.array(vertices,dtype='<f4'),np.array(normals,dtype='<f4'),np.array(triangles,dtype='i8'),features
def main():
    source=R/'build_out/polish129_cleanup_pilot/Wardale 5AT';receipt=json.loads((source.parent/'receipt.json').read_text());assert hashlib.sha256((source/'ccl_bundle').read_bytes()).hexdigest()==receipt['sha256']
    out=R/'build_out/polish129_waterglass_pilot_v3';assert not out.exists()
    e=UnityPy.load(str(source/'ccl_bundle'));o={x.path_id:x for x in e.objects};before={i:hashlib.sha256(x.get_raw_data()).hexdigest() for i,x in o.items()}
    obj=o[MID];old=obj.read_typetree();after=copy.deepcopy(old);h=MeshHandler(obj.read());h.process();count=old['m_VertexData']['m_VertexCount'];streams=h.get_streams(h.src.m_VertexData.m_Channels,count)
    raw=bytes(h.src.m_VertexData.m_DataSize)
    v,n,f,features=geometry();blocks=[];preserved=[];stride=sum(s.stride for s in streams)
    channels=old['m_VertexData']['m_Channels']
    values={0:v,1:n,2:np.tile([1,0,0,1],(len(v),1)),4:np.zeros((len(v),2)),6:np.zeros((len(v),3))}
    for si,s in enumerate(streams):
        if not s.stride:continue
        oldblock=raw[s.offset:s.offset+count*s.stride];extra=np.zeros((len(v),s.stride),dtype='u1')
        for k,ch in enumerate(channels):
            if not ch['dimension'] or ch['stream']!=si:continue
            assert ch['format']==0
            dim=ch['dimension'];a=values.get(k,np.zeros((len(v),dim)));assert a.shape==(len(v),dim)
            extra[:,ch['offset']:ch['offset']+4*dim]=np.asarray(a,dtype='<f4').view('u1').reshape(len(v),4*dim)
        preserved.append((sum(map(len,blocks)),oldblock));block=oldblock+extra.tobytes();blocks.extend([block,bytes((-len(block))%16)])
    after['m_VertexData'].update(m_VertexCount=count+len(v),m_DataSize=b''.join(blocks))
    original=np.concatenate([np.asarray(q).reshape(-1,3) for q in h.get_triangles()]);assert len(after['m_SubMeshes'])==1
    faces=np.concatenate([original,f+count]);after['m_IndexFormat']=int(count+len(v)>65535);after['m_IndexBuffer']=faces.astype('<u4' if after['m_IndexFormat'] else '<u2').tobytes()
    points=np.concatenate([np.asarray(h.m_Vertices),v]);lo=points.min(0);hi=points.max(0);bounds=dict(m_Center=dict(zip('xyz',((lo+hi)/2).tolist())),m_Extent=dict(zip('xyz',((hi-lo)/2).tolist())))
    after['m_LocalAABB']=bounds;after['m_SubMeshes'][0].update(firstByte=0,indexCount=faces.size,baseVertex=0,firstVertex=0,vertexCount=len(points),localAABB=bounds)
    obj.save_typetree(after);package=out/'Wardale 5AT';shutil.copytree(source,package);dest=package/'ccl_bundle';dest.write_bytes(next(iter(e.files.values())).save(packer=(67,65)))
    ce=UnityPy.load(str(dest));co={x.path_id:x for x in ce.objects};assert set(co)==set(o)
    for i,x in co.items():
        if i!=MID:assert hashlib.sha256(x.get_raw_data()).hexdigest()==before[i]
    ct=co[MID].read_typetree()
    for offset,oldblock in preserved:assert bytes(ct['m_VertexData']['m_DataSize'])[offset:offset+len(oldblock)]==oldblock
    hh=MeshHandler(co[MID].read());hh.process();vv=np.asarray(hh.m_Vertices);nn=np.asarray(hh.m_Normals);ff=np.concatenate([np.asarray(q).reshape(-1,3) for q in hh.get_triangles()]);assert np.array_equal(ff[:len(original)],original)
    assert np.isfinite(vv).all() and np.all(np.linalg.norm(nn,axis=1)>.99)
    assert np.all(np.linalg.norm(np.cross(vv[ff[:,1]]-vv[ff[:,0]],vv[ff[:,2]]-vv[ff[:,0]]),axis=1)>0)
    crc=0
    for file in next(iter(ce.files.values())).files.values():crc=zlib.crc32(file.reader.bytes if hasattr(file,'reader') else file.bytes,crc)
    report=dict(status='ONE water-glass geometry pilot; no visual or clearance acceptance yet',candidate=str(dest),candidate_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),candidate_crc=crc,baseline=str(source/'ccl_bundle'),changed_mesh=MID,old_vertex_records_and_faces_exact=True,all_other_objects_exact=True,new_geometry_AO='selector zero deliberately neutral; fresh charts and bake REQUIRED',features=features,delta=dict(triangles=len(f),vertices=len(v),vertex_buffer_bytes=len(v)*stride,renderers=0,materials=0,texture_bytes=0),limitations=['only left gauge; prototype routing interpreted','shared renderer across LODs; transition and cost review pending','damage/fallback coverage inspection pending','intersections and control swept clearance not yet checked','fresh affected fixed-context AO required'])
    (out/'receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
