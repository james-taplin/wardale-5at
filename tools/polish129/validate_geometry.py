"""Independent full reload audit against the exact CP128 bundle."""
from author_core import *
import argparse
ap=argparse.ArgumentParser();ap.add_argument('receipt');args=ap.parse_args()
receipt=json.loads(Path(args.receipt).read_text()) if False else json.loads(__import__('pathlib').Path(args.receipt).read_text())
base=UnityPy.load(str(R/'build_out/artwork128_ao_full_review/Wardale 5AT/ccl_bundle'));cand=UnityPy.load(receipt['candidate']);bo={o.path_id:o for o in base.objects};co={o.path_id:o for o in cand.objects}
assert set(bo)==set(co),'This audit expects geometry-only staging'
changes=[];errors=[];cost=dict(vertices=0,triangles=0,vertex_bytes=0);protected=0
for mid,obj in co.items():
    raw=obj.get_raw_data();old=bo[mid].get_raw_data()
    if raw==old:protected+=1;continue
    assert obj.type.name=='Mesh',('Protected non-mesh changed',mid,obj.type.name)
    h=MeshHandler(obj.read());h.process();b=MeshHandler(bo[mid].read());b.process()
    v=np.asarray(h.m_Vertices,dtype=float);n=np.asarray(h.m_Normals,dtype=float);f=np.concatenate([np.array(t,dtype=int).reshape(-1,3) for t in h.get_triangles()]);used=np.unique(f)
    bv=np.asarray(b.m_Vertices,dtype=float);bf=np.concatenate([np.array(t,dtype=int).reshape(-1,3) for t in b.get_triangles()]);area=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)*.5
    crossn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);dot=np.einsum('ij,ij->i',crossn,n[f].mean(1));lens=np.linalg.norm(n[used],axis=1)
    row=dict(id=mid,name=h.src.m_Name,vertices=len(v),triangles=len(f),nonfinite=int(np.sum(~np.isfinite(v[used]))+np.sum(~np.isfinite(n[used]))),zero_normals=int(np.sum(lens<1e-10)),zero_area=int(np.sum(area==0)),tiny_nonzero=int(np.sum((area>0)&(area<1e-12))),opposed_face_normal=int(np.sum(dot< -1e-10)))
    if row['nonfinite'] or row['zero_normals'] or row['zero_area']:errors.append(row)
    cost['vertices']+=len(v)-len(bv);cost['triangles']+=len(f)-len(bf);cost['vertex_bytes']+=len(h.src.m_VertexData.m_DataSize)-len(b.src.m_VertexData.m_DataSize);changes.append(row)
report=dict(status='passed finite normals and zero-area checks' if not errors else 'FAILED',candidate_sha256=hashlib.sha256(__import__('pathlib').Path(receipt['candidate']).read_bytes()).hexdigest(),protected_byte_exact_objects=protected,all_changed_objects_are_visual_meshes=True,cost=cost,errors=errors,changed_meshes=changes,limits='Face-normal opposition is diagnostic: intentional internal/two-sided surfaces require review. Does not establish motion clearance or live performance.')
out=__import__('pathlib').Path(args.receipt).parent/'geometry-audit.json';out.write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ['changed_meshes','errors']},indent=2));assert not errors,errors

