"""Extract actual retained boundary edges for the pending front-loft stitch.

Read-only: uses V6's real clipped mesh, including frozen polished paint skins.
Does not invent an analytic approximation or alter paint UVs.
"""
from pathlib import Path
import sys,json
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/asset_reader'))
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
DIR=ROOT/'reference/cp106_artwork/geometry_v6_blank_loft'
plan=json.loads((DIR/'geometry-manifest.json').read_text(encoding='utf-8-sig'))
row=next(r for r in plan['meshes'] if r['part']=='fairing_valance' and r['lod']==0)
env=UnityPy.load(str(DIR/'artwork106_geometry_support'))
obj=next(o for o in env.objects if o.type.name=='Mesh' and o.read_typetree()['m_Name']==row['support_mesh_name'])
h=MeshHandler(obj.read());h.process();m=np.asarray(row['root_matrix']).reshape(4,4,order='F')
p=(np.c_[np.asarray(h.m_Vertices),np.ones(len(h.m_Vertices))]@m.T)[:,:3]
n=np.asarray(h.m_Normals)@np.linalg.inv(m[:3,:3]);n/=np.linalg.norm(n,axis=1)[:,None]
weld={};slots=[]
for v in p:
    key=tuple(np.round(v,6));slots.append(weld.setdefault(key,len(weld)))
edges={};owners={}
for sub,triangles in enumerate(h.get_triangles()):
    for tri in triangles:
        for a,b in zip(tri,np.roll(tri,-1)):
            key=tuple(sorted((slots[a],slots[b])));edges[key]=edges.get(key,0)+1;owners[key]=(int(a),int(b),sub)
out={}
for label,axis,value in [('lower',1,1.2),('rear',2,5.9)]:
    output=[]
    for key,count in edges.items():
        if count!=1:continue
        a,b,sub=owners[key]
        if max(abs(p[a,axis]-value),abs(p[b,axis]-value))>.00005:continue
        output.append(dict(a=p[a].tolist(),b=p[b].tolist(),normal_a=n[a].tolist(),normal_b=n[b].tolist(),submesh=sub))
    out[label]=output
target=ROOT/'reference/cp106_artwork/front-retained-boundary.json'
target.write_text(json.dumps(dict(source='V6 actual retained native fairing LOD0',
                                boundary_requires_stitch_not_complete=True,edges=out),indent=2))
print(target,{k:len(v) for k,v in out.items()})
