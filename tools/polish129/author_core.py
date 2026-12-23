"""Bounded visual-mesh editing on staged native assets; no runtime additions."""
from capture_baseline import R,OUT
import copy,hashlib,json,shutil,zlib
import numpy as np
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
from UnityPy.streams import EndianBinaryReader

class Geometry:
    def __init__(self):self.v=[];self.n=[];self.f=[];self.uv=[]
    def face(self,points,normals,uv=None):
        p=np.asarray(points,float);ns=np.asarray(normals,float)
        if ns.ndim==1:ns=np.tile(ns,(len(p),1))
        k=len(self.v);self.v.extend(p);self.n.extend(ns);self.uv.extend(np.zeros((len(p),2)) if uv is None else uv)
        for j in range(1,len(p)-1):
            face=[k,k+j,k+j+1];cross=np.cross(p[j]-p[0],p[j+1]-p[0])
            if np.linalg.norm(cross)<1e-14:continue
            if cross@ns[[0,j,j+1]].mean(0)<0:face.reverse()
            self.f.append(face)
    def box(self,lo,hi):
        lo=np.array(lo,float);hi=np.array(hi,float);assert np.all(hi>lo)
        for axis in range(3):
            others=[i for i in range(3) if i!=axis]
            for end in [0,1]:
                points=[];n=np.zeros(3);n[axis]=end*2-1
                for u,v in [(0,0),(1,0),(1,1),(0,1)]:
                    q=lo.copy();q[axis]=hi[axis] if end else lo[axis];q[others[0]]=hi[others[0]] if u else lo[others[0]];q[others[1]]=hi[others[1]] if v else lo[others[1]];points.append(q)
                self.face(points,n)
    def lathe(self,origin,axis,profile,seg=24,caps=True):
        origin=np.asarray(origin,float);axis=np.asarray(axis,float);axis/=np.linalg.norm(axis)
        u=np.cross(axis,[0,0,1] if abs(axis[2])<.9 else [0,1,0]);u/=np.linalg.norm(u);v=np.cross(axis,u)
        for (a,ra),(b,rb) in zip(profile,profile[1:]):
            slope=np.array([b-a,ra-rb]);slope/=np.linalg.norm(slope)
            for k in range(seg):
                aa=2*np.pi*k/seg;bb=2*np.pi*(k+1)/seg;na=u*np.cos(aa)+v*np.sin(aa);nb=u*np.cos(bb)+v*np.sin(bb)
                self.face([origin+axis*a+na*ra,origin+axis*b+na*rb,origin+axis*b+nb*rb,origin+axis*a+nb*ra],[na*slope[0]+axis*slope[1],na*slope[0]+axis*slope[1],nb*slope[0]+axis*slope[1],nb*slope[0]+axis*slope[1]])
        if caps:
            for end,(t,r) in enumerate([profile[0],profile[-1]]):
                c=origin+axis*t;n=axis*(1 if end else -1)
                for k in range(seg):
                    a=2*np.pi*k/seg;b=2*np.pi*(k+1)/seg;self.face([c,c+r*(u*np.cos(a)+v*np.sin(a)),c+r*(u*np.cos(b)+v*np.sin(b))],n)
    def tube(self,a,b,r,seg=16):
        a=np.array(a,float);d=np.array(b,float)-a;self.lathe(a,d,[(0,r),(np.linalg.norm(d),r)],seg)
    def bolt(self,p,axis,r=.006,length=.004,seg=6):
        self.lathe(p,axis,[(0,r*.85),(.0007,r),(max(.001,length-.0007),r),(length,r*.85)],seg)
    def rounded_box(self,lo,hi,r=.008):
        lo=np.array(lo,float);hi=np.array(hi,float);innerlo=lo+r;innerhi=hi-r;assert np.all(innerhi>innerlo)
        grids=[np.array([lo[k],lo[k]+r*.2,lo[k]+r*.55,lo[k]+r,hi[k]-r,hi[k]-r*.55,hi[k]-r*.2,hi[k]]) for k in range(3)]
        for axis in range(3):
            others=[k for k in range(3) if k!=axis]
            for end in [0,1]:
                for i in range(7):
                    for j in range(7):
                        pts=[];ns=[]
                        for a,b in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]:
                            p=lo.copy();p[axis]=hi[axis] if end else lo[axis];p[others[0]]=grids[others[0]][a];p[others[1]]=grids[others[1]][b];q=np.clip(p,innerlo,innerhi);n=p-q;n/=np.linalg.norm(n);pts.append(q+r*n);ns.append(n)
                        self.face(pts,ns)
    def arrays(self):
        v=np.array(self.v,dtype='f4');n=np.array(self.n,dtype='f4');uv=np.array(self.uv,dtype='f4');f=np.array(self.f,dtype='i8')
        # Weld equal full records; preserve hard seams, cap normals and UVs.
        records=np.c_[v,n,uv];_,first,inv=np.unique(records,axis=0,return_index=True,return_inverse=True)
        return v[first],n[first],inv[f],uv[first]

def closest_uv(points,vertices,faces,uv):
    """Closest triangle/edge interpolation, chunked; preserves atlas identity."""
    tris=vertices[faces].astype(float);a=tris[:,0];ab=tris[:,1]-a;ac=tris[:,2]-a
    d00=(ab*ab).sum(1);d01=(ab*ac).sum(1);d11=(ac*ac).sum(1);den=d00*d11-d01*d01
    out=[]
    for p in points:
        ap=p-a;d20=(ap*ab).sum(1);d21=(ap*ac).sum(1)
        s=np.divide(d11*d20-d01*d21,den,out=np.zeros_like(den),where=abs(den)>1e-24);t=np.divide(d00*d21-d01*d20,den,out=np.zeros_like(den),where=abs(den)>1e-24)
        bary=np.c_[1-s-t,s,t];q=np.einsum('fi,fij->fj',bary,tris);dist=((q-p)**2).sum(1);dist[(bary.min(1)<0)|(abs(den)<1e-24)]=np.inf
        best=int(np.argmin(dist));bd=dist[best];weights=bary[best]
        for i,j in [(0,1),(1,2),(2,0)]:
            edge=tris[:,j]-tris[:,i];dd=(edge*edge).sum(1);fraction=np.clip(np.divide(((p-tris[:,i])*edge).sum(1),dd,out=np.zeros_like(dd),where=dd>0),0,1);q=tris[:,i]+fraction[:,None]*edge;d=((q-p)**2).sum(1);ix=int(np.argmin(d))
            if d[ix]<bd:bd=d[ix];best=ix;weights=np.zeros(3);weights[i]=1-fraction[ix];weights[j]=fraction[ix]
        out.append(weights@uv[faces[best]])
    return np.array(out,dtype='f4')

class Stage:
    def __init__(self,source):
        self.source=source;self.e=UnityPy.load(str(source/'ccl_bundle'));self.o={x.path_id:x for x in self.e.objects};self.before={i:hashlib.sha256(x.get_raw_data()).hexdigest() for i,x in self.o.items()};self.rows=json.loads((OUT/'baseline.json').read_text())['renderers'];self.materials={m['id']:m['name'] for m in json.loads((OUT/'material-uv-inventory.json').read_text())['materials']};self.edits=[];self.done=set();self.collider_meshes={x.read_typetree()['m_Mesh']['m_PathID'] for x in self.o.values() if x.type.name=='MeshCollider'}
    def decode(self,mid):
        obj=self.o[mid];h=MeshHandler(obj.read());h.process();attrs={0:np.asarray(h.m_Vertices,dtype='f4'),1:np.asarray(h.m_Normals,dtype='f4')}
        for k,name in [(2,'m_Tangents'),(3,'m_Colors')]+[(4+j,'m_UV'+str(j)) for j in range(8)]:
            a=getattr(h,name,None)
            if a:attrs[k]=np.array(a,dtype='f4')
        return obj,h,attrs,[np.array(q,dtype='i8').reshape(-1,3) for q in h.get_triangles()]
    def append(self,row,g,label,slot=0,sample=None,remove=None,local=False,uv_transfer=False):
        mid=row['mesh_id'];key=(mid,label,slot)
        if key in self.done:return
        assert mid not in self.collider_meshes,('visual mesh also collider',row['path'])
        obj,h,attrs,parts=self.decode(mid);before=obj.read_typetree();after=copy.deepcopy(before);count=len(attrs[0]);v,n,f,uv=g.arrays();assert len(f)
        if not local:
            m=np.array(row['matrix']);iv=np.linalg.inv(m);v=v@iv[:3,:3].T+iv[:3,3];n=n@m[:3,:3];n/=np.linalg.norm(n,axis=1)[:,None]
            if np.linalg.det(m[:3,:3])<0:f=f[:,[0,2,1]]
        sourcefaces=parts[slot] if remove is None else parts[slot][remove]
        if uv_transfer:
            # These replacements are uniform-finish hardware. Independent
            # nearest-point UVs can cross unrelated packed atlas islands.
            # Sample inside the largest original face of this exact part.
            sf=attrs[0][sourcefaces];areas=np.linalg.norm(np.cross(sf[:,1]-sf[:,0],sf[:,2]-sf[:,0]),axis=1)
            donor=sourcefaces[int(np.argmax(areas))];uv=np.tile(attrs[4][donor].mean(0),(len(v),1))
        elif sample is not None:
            p=np.array(sample,float)
            if not local:p=p@iv[:3,:3].T+iv[:3,3]
            uv=np.tile(closest_uv([p],attrs[0],parts[slot],attrs[4])[0],(len(v),1))
        raw=bytes(h.src.m_VertexData.m_DataSize);streams=h.get_streams(h.src.m_VertexData.m_Channels,count);blocks=[];channels=before['m_VertexData']['m_Channels']
        tangent=np.cross(n,np.tile([0,0,1.],(len(n),1)));bad=np.linalg.norm(tangent,axis=1)<.1;tangent[bad]=np.cross(n[bad],[0,1.,0]);tangent/=np.linalg.norm(tangent,axis=1)[:,None]
        values={0:v,1:n,2:np.c_[tangent,np.ones(len(v))],3:np.ones((len(v),4)),4:uv,6:np.zeros((len(v),3))}
        for si,s in enumerate(streams):
            if not s.stride:continue
            extra=np.zeros((len(v),s.stride),dtype='u1')
            for k,ch in enumerate(channels):
                if not ch['dimension'] or ch['stream']!=si:continue
                assert ch['format']==0,(mid,k,ch)
                dim=ch['dimension'];val=values.get(k,np.zeros((len(v),dim)))
                if k==6:val=np.zeros((len(v),dim))
                assert val.shape==(len(v),dim),(k,dim,val.shape)
                extra[:,ch['offset']:ch['offset']+4*dim]=np.asarray(val,dtype='<f4').view('u1').reshape(len(v),4*dim)
            block=raw[s.offset:s.offset+count*s.stride]+extra.tobytes();blocks.extend([block,bytes((-len(block))%16)])
        after['m_VertexData'].update(m_VertexCount=count+len(v),m_DataSize=b''.join(blocks));after['m_StreamData']=dict(offset=0,size=0,path='')
        removed=int(np.sum(remove)) if remove is not None else 0
        if remove is not None:parts[slot]=parts[slot][~remove]
        parts[slot]=np.concatenate([parts[slot],f+count]);after['m_IndexFormat']=int(count+len(v)>65535);item=4 if after['m_IndexFormat'] else 2;after['m_IndexBuffer']=np.concatenate(parts).astype('<u4' if item==4 else '<u2').tobytes()
        xyz=np.concatenate([attrs[0],v]);lo=xyz.min(0);hi=xyz.max(0);bounds=dict(m_Center=dict(zip('xyz',((lo+hi)/2).tolist())),m_Extent=dict(zip('xyz',((hi-lo)/2).tolist())));after['m_LocalAABB']=bounds;offset=0
        for sub,p in zip(after['m_SubMeshes'],parts):
            sub.update(firstByte=offset,indexCount=p.size,baseVertex=0,firstVertex=int(p.min()) if p.size else 0,vertexCount=int(p.max()-p.min()+1) if p.size else 0,localAABB=bounds);offset+=p.size*item
        assert np.isfinite(xyz).all() and np.isfinite(n).all();cross=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);assert np.all(np.linalg.norm(cross,axis=1)>1e-12),(label,'degenerate')
        saved=obj.save_typetree(after)
        # This bundled UnityPy version writes .data but reads the old reader.
        # Rebind only this ObjectReader so subsequent edits accumulate correctly.
        obj.reader=EndianBinaryReader(saved,endian=obj.reader.endian);obj.byte_start=0;obj.byte_size=len(saved)
        assert obj.read_typetree()['m_VertexData']['m_VertexCount']==count+len(v)
        self.done.add(key);self.edits.append(dict(label=label,path=row['path'],mesh_id=mid,slot=slot,added_vertices=len(v),added_triangles=len(f),removed_triangles=removed,old_vertex_records_preserved=True,new_AO='neutral pending fresh bake',vertex_bytes_delta=len(after['m_VertexData']['m_DataSize'])-len(before['m_VertexData']['m_DataSize'])))
    def export(self,name):
        out=R/'build_out'/name;assert not out.exists();package=out/'Wardale 5AT';shutil.copytree(self.source,package);dest=package/'ccl_bundle';dest.write_bytes(next(iter(self.e.files.values())).save(packer=(67,65)))
        e=UnityPy.load(str(dest));o={x.path_id:x for x in e.objects};changed={e['mesh_id'] for e in self.edits};assert set(o)==set(self.o)
        for i,x in o.items():
            if i not in changed:assert hashlib.sha256(x.get_raw_data()).hexdigest()==self.before[i],i
            else:assert hashlib.sha256(x.get_raw_data()).digest()==hashlib.sha256(self.o[i].get_raw_data()).digest(),('saved edited mesh differs',i)
        crc=0
        for file in next(iter(e.files.values())).files.values():crc=zlib.crc32(file.reader.bytes if hasattr(file,'reader') else file.bytes,crc)
        report=dict(status='visual geometry stage; fresh AO and acceptance pending',candidate=str(dest),candidate_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),candidate_crc=crc,baseline=str(self.source/'ccl_bundle'),edits=self.edits,changed_meshes=len(changed),all_other_objects_byte_exact=True,delta=dict(triangles=sum(e['added_triangles']-e['removed_triangles'] for e in self.edits),vertices=sum(e['added_vertices'] for e in self.edits),vertex_bytes=sum(e['vertex_bytes_delta'] for e in self.edits),renderers=0,materials=0,textures=0))
        (out/'receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='edits'},indent=2),flush=True)
