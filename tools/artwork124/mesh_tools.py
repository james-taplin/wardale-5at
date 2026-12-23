"""Small UnityPy mesh helpers for bounded static-visual deltas."""
import copy,hashlib,zlib,sys
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'tools/asset_reader'),str(R/'tools/artwork112')]
from UnityPy.helpers.MeshHelper import MeshHandler
ref=lambda i:dict(m_FileID=0,m_PathID=int(i))
NAMES=['m_Vertices','m_Normals','m_Tangents','m_Colors']+['m_UV'+str(i)for i in range(8)]

def read_mesh(obj):
 h=MeshHandler(obj.read());h.process();a={}
 for ch,name in enumerate(NAMES):
  value=getattr(h,name,None)
  if value:a[ch]=np.asarray(value,dtype='f4')[:,:h.src.m_VertexData.m_Channels[ch].dimension]
 return a,[np.asarray(f,dtype='i4').reshape(-1,3)for f in h.get_triangles()]

def write_mesh(obj,attrs,parts,name=None):
 t=copy.deepcopy(obj.read_typetree());count=len(attrs[0]);channels=[dict(stream=0,offset=0,format=0,dimension=0)for _ in t['m_VertexData']['m_Channels']];arrays=[];offset=0
 for ch,value in sorted(attrs.items()):
  value=np.asarray(value,dtype='<f4');assert len(value)==count and np.isfinite(value).all(),(ch,value.shape)
  channels[ch]=dict(stream=0,offset=offset,format=0,dimension=value.shape[1]);arrays.append(value);offset+=value.shape[1]*4
 t['m_VertexData'].update(m_VertexCount=count,m_Channels=channels,m_DataSize=np.concatenate(arrays,axis=1).astype('<f4').tobytes());t['m_StreamData']=dict(offset=0,size=0,path='')
 t['m_IndexFormat']=1;parts=[np.asarray(x,dtype='<u4').reshape(-1,3)for x in parts];t['m_IndexBuffer']=b''.join(p.tobytes()for p in parts);subtemplate=t['m_SubMeshes'][0];subs=[];start=0
 lo=attrs[0].min(0);hi=attrs[0].max(0);bounds=lambda lo,hi:dict(m_Center=dict(zip('xyz',map(float,(lo+hi)/2))),m_Extent=dict(zip('xyz',map(float,(hi-lo)/2))))
 for p in parts:
  assert p.size
  value=copy.deepcopy(subtemplate);v=attrs[0][p.ravel()];value.update(firstByte=start,indexCount=p.size,baseVertex=0,firstVertex=int(p.min()),vertexCount=int(p.max()-p.min()+1),localAABB=bounds(v.min(0),v.max(0)));subs.append(value);start+=p.nbytes
 t['m_SubMeshes']=subs;t['m_LocalAABB']=bounds(lo,hi)
 if name:t['m_Name']=name
 obj.save_typetree(t)

def tangents(a,parts):
 n=a[1].astype('f8');n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-20);a[1]=n.astype('f4');v=a[0];uv=a[4];tan=np.zeros(n.shape);bit=np.zeros(n.shape)
 for f in parts:
  p=v[f];q=uv[f];e1=p[:,1]-p[:,0];e2=p[:,2]-p[:,0];d=q[:,1]-q[:,0];e=q[:,2]-q[:,0];det=d[:,0]*e[:,1]-d[:,1]*e[:,0];valid=abs(det)>1e-14;s=np.zeros(e1.shape);b=np.zeros(e1.shape);s[valid]=(e1[valid]*e[valid,1,None]-e2[valid]*d[valid,1,None])/det[valid,None];b[valid]=(e2[valid]*d[valid,0,None]-e1[valid]*e[valid,0,None])/det[valid,None]
  for j in range(3):np.add.at(tan,f[:,j],s);np.add.at(bit,f[:,j],b)
 tan-=n*np.sum(n*tan,axis=1,keepdims=True);length=np.linalg.norm(tan,axis=1);bad=length<1e-10;helper=np.tile([0.,1.,0.],(len(n),1));helper[abs(n[:,1])>.9]=[1,0,0];tan[bad]=np.cross(helper[bad],n[bad]);tan/=np.maximum(np.linalg.norm(tan,axis=1,keepdims=True),1e-20);a[2]=np.c_[tan,np.where(np.sum(np.cross(n,tan)*bit,1)<0,-1,1)].astype('f4')

def add_object(objects,template,label,tree):
 i=int.from_bytes(hashlib.sha256(('5AT124/'+label).encode()).digest()[:8],'little',signed=True);assert i not in objects
 x=copy.copy(objects[template]);x.path_id=i;x.data=None;x.assets_file=objects[template].assets_file;x.save_typetree(tree);x.assets_file.objects[i]=x;objects[i]=x;return i

def crc(env):
 result=0
 for f in next(iter(env.files.values())).files.values():result=zlib.crc32(f.reader.bytes if hasattr(f,'reader')else f.bytes,result)
 return result
