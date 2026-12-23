"""Read-only exact CP128 snapshot. Never substitutes archived CP127 mesh IDs."""
from pathlib import Path
import sys,json,hashlib,collections
import numpy as np
R=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(R/'tools/asset_reader'),str(R/'tools/ao128')]
import inventory
from UnityPy.helpers.MeshHelper import MeshHandler
OUT=R/'reference/cp129_polish'
B=R/'build_out/artwork128_ao_full_review/Wardale 5AT/ccl_bundle'
PIN='66a8d3c314f2c070111dbebea172b238aa4a4186b632bc4bb38ba2b5a24cb835'
def main():
    OUT.mkdir(exist_ok=True)
    inventory.B=B;inventory.PIN=PIN;inventory.OUT=OUT
    inventory.main()
    inv=json.loads((OUT/'material-uv-inventory.json').read_text())
    e,o,t,name=inventory.load_context()
    old=json.loads((R/'reference/cp128_ao/geometry-inventory.json').read_text())
    oldrows={r['renderer_id']:r for r in old['renderers']+old['exclusions']}
    hashes={str(i):dict(type=x.type.name,sha256=hashlib.sha256(x.get_raw_data()).hexdigest()) for i,x in o.items()}
    (OUT/'object-hashes.json').write_text(json.dumps(hashes,indent=2))
    meshdir=OUT/'geometry';meshdir.mkdir(exist_ok=True)
    metrics={};defects=[]
    for mid in sorted({r['mesh_id'] for r in inv['renderers']}):
        if mid not in o or o[mid].type.name!='Mesh':continue
        h=MeshHandler(o[mid].read());h.process()
        v=np.asarray(h.m_Vertices,dtype='f4')[:,:3];n=np.asarray(h.m_Normals,dtype='f4')[:,:3]
        parts=[np.asarray(q,dtype='i8').reshape(-1,3) for q in h.get_triangles()];f=np.concatenate(parts)
        vd=v.astype('f8');cross=np.cross(vd[f[:,1]]-vd[f[:,0]],vd[f[:,2]]-vd[f[:,0]])
        a=np.linalg.norm(cross,axis=1)*.5
        attrs=dict(vertices=v,normals=n,triangles=f,counts=np.array([len(p) for p in parts]))
        for k in range(8):
            value=getattr(h,'m_UV'+str(k),None)
            if value:attrs['uv'+str(k)]=np.asarray(value,dtype='f4')
        np.savez_compressed(meshdir/(str(mid)+'.npz'),**attrs)
        row=dict(id=mid,name=name(mid),vertices=len(v),triangles=len(f),zero_normals=int((np.linalg.norm(n,axis=1)<1e-10).sum()),collapsed_faces=int((a==0).sum()),nonzero_microfaces_below_1e12=int(((a>0)&(a<=1e-12)).sum()),nonfinite=sum(int((~np.isfinite(x)).sum()) for x in attrs.values()),vertex_bytes=len(t(mid)['m_VertexData']['m_DataSize']))
        metrics[mid]=row
        if row['zero_normals'] or row['collapsed_faces'] or row['nonfinite']:defects.append(row)
    rows=[]
    for r in inv['renderers']:
        rr=dict(r);prior=oldrows.get(r['renderer_id'],{})
        rr['archived_mesh_id']=prior.get('mesh_id')
        for k in ['lod','lod_levels','receiver_mode','receiver_group','bake_mode','rigid_group','reason']:
            if k in prior:rr[k]=prior[k]
        rows.append(rr)
    report=dict(source=str(B),sha256=PIN,renderers=rows,meshes=list(metrics.values()),defects=defects,object_count=len(o),object_types=dict(collections.Counter(x.type.name for x in o.values())),unique_mesh_vertex_bytes=sum(x['vertex_bytes'] for x in metrics.values()),texture_bytes=sum(t(i).get('m_CompleteImageSize',0) for i,x in o.items() if x.type.name=='Texture2D'),notes=['Current MeshFilter references resolved from CP128; archived IDs only provenance.','Snapshot is static serialized evidence, not gameplay or visual approval.'])
    (OUT/'baseline.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(dict(defects=defects,renderers=len(rows),meshes=len(metrics),objects=len(o)),indent=2))
if __name__=='__main__':main()
