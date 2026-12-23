"""Read-only ray survey of the accepted V3 fairing for the cheek insert."""
from pathlib import Path
import sys,json
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools/asset_reader')]
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
DIR=ROOT/'reference/cp106_artwork/geometry_v3'
plan=json.loads((DIR/'geometry-manifest.json').read_text(encoding='utf-8-sig'))
row=next(x for x in plan['meshes'] if x['part']=='fairing_valance' and x['lod']==0)
env=UnityPy.load(str(DIR/'artwork106_geometry_support'))
obj=next(o for o in env.objects if o.type.name=='Mesh' and o.read_typetree()['m_Name']==row['support_mesh_name'])
h=MeshHandler(obj.read()); h.process()
v=np.asarray(h.m_Vertices); matrix=np.asarray(row['root_matrix']).reshape(4,4,order='F')
v=(np.c_[v,np.ones(len(v))]@matrix.T)[:,:3]
tri=np.concatenate([np.asarray(x) for x in h.get_triangles()])
a,b,c=v[tri[:,0]],v[tri[:,1]],v[tri[:,2]]
n=np.asarray([0,.55,.83516465]); n/=np.linalg.norm(n)
t=np.asarray([0,n[2],-n[1]]); p=np.asarray([.90,1.67,6.60])
direction=-n;e1=b-a;e2=c-a;q=np.cross(np.broadcast_to(direction,e2.shape),e2);det=(e1*q).sum(1);valid=np.abs(det)>1e-10
def ray(u,w):
    origin=p+np.asarray([u,0,0])+t*w+n*.90
    s=origin-a; inv=np.divide(1,det,out=np.zeros_like(det),where=valid)
    uu=(s*q).sum(1)*inv;qq=np.cross(s,e1);vv=(qq*direction).sum(1)*inv;dist=(qq*e2).sum(1)*inv
    good=valid&(uu>=-1e-6)&(vv>=-1e-6)&(uu+vv<=1.000001)&(dist>=0)&(dist<1.7)
    return None if not good.any() else float(.90-dist[good].min())
samples=[]
for i in range(96):
    angle=i*2*np.pi/96;u=.390*np.cos(angle);w=.370*np.sin(angle)
    samples.append(dict(angle=float(angle),u=float(u),v=float(w),depth=ray(u,w)))
out=ROOT/'reference/cp106_artwork/lamp-body-probe.json'
out.write_text(json.dumps(samples,indent=2));print(out)
print('misses',[(i,round(s['u'],3),round(s['v'],3)) for i,s in enumerate(samples) if s['depth'] is None])
print('depth range',[min(s['depth'] for s in samples if s['depth'] is not None),max(s['depth'] for s in samples if s['depth'] is not None)])
