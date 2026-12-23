from author_core import *
from pathlib import Path
r=R/'build_out/polish129_geometry_clearance_v2';receipt=json.loads((r/'receipt.json').read_text());audit=json.loads((r/'geometry-audit.json').read_text())
a=UnityPy.load(str(R/'build_out/artwork128_ao_full_review/Wardale 5AT/ccl_bundle'));b=UnityPy.load(receipt['candidate']);aa={o.path_id:o for o in a.objects};bb={o.path_id:o for o in b.objects};rows=[]
for row in audit['changed_meshes']:
 if not row['opposed_face_normal']:continue
 mid=row['id'];old=MeshHandler(aa[mid].read());old.process();new=MeshHandler(bb[mid].read());new.process()
 def data(h):
  v=np.array(h.m_Vertices,dtype='f4');n=np.array(h.m_Normals);f=np.concatenate([np.array(x,dtype=int).reshape(-1,3)for x in h.get_triangles()]);dot=np.einsum('ij,ij->i',np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),n[f].mean(1));return v,f,dot
 ov,of,od=data(old);v,f,d=data(new);known={ov[t].tobytes() for t in of[od< -1e-10]};bad=[int(i)for i in np.flatnonzero(d< -1e-10)if v[f[i]].tobytes()not in known]
 rows.append(dict(mesh=mid,name=row['name'],old_opposed=int((od< -1e-10).sum()),new_opposed=int((d< -1e-10).sum()),new_unmatched_faces=bad,new_unmatched_centres=v[f[bad]].mean(1).tolist()if bad else[]))
report=dict(status='passed_no_new_opposed_faces'if all(not x['new_unmatched_faces']for x in rows)else'requires_review',rows=rows)
(r/'face-orientation-audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)

