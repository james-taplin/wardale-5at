"""Independent exported-pilot checks; does not claim swept-volume acceptance."""
from capture_baseline import R,OUT
import json,hashlib
import numpy as np
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
def main():
    package=R/'build_out/polish129_waterglass_pilot_v3';receipt=json.loads((package/'receipt.json').read_text());file=package/'Wardale 5AT/ccl_bundle'
    assert hashlib.sha256(file.read_bytes()).hexdigest()==receipt['candidate_sha256']
    e=UnityPy.load(str(file));o={x.path_id:x for x in e.objects};obj=o[receipt['changed_mesh']];h=MeshHandler(obj.read());h.process()
    v=np.asarray(h.m_Vertices,dtype='f8');n=np.asarray(h.m_Normals,dtype='f8');f=np.concatenate([np.asarray(q).reshape(-1,3) for q in h.get_triangles()]);old=np.load(OUT/'geometry'/('-255604021100694185.npz'));new=f[len(old['triangles']):]
    cross=np.cross(v[new[:,1]]-v[new[:,0]],v[new[:,2]]-v[new[:,0]]);aligned=np.einsum('ij,ij->i',cross,n[new].mean(1));assert np.all(aligned>0)
    original_faces=f[:len(old['triangles'])];assert np.array_equal(original_faces,old['triangles'])
    uv=np.asarray(h.m_UV2);assert np.all(uv[len(old['vertices']):,2]==0)
    report=dict(status='passed bounded exported geometry checks; clearance and appearance not certified',sha256=receipt['candidate_sha256'],new_faces=len(new),new_faces_with_positive_winding_normal_alignment=int((aligned>0).sum()),minimum_new_face_area=float(np.linalg.norm(cross,axis=1).min()/2),new_normals_unit=bool(np.allclose(np.linalg.norm(n[len(old['vertices']):],axis=1),1,atol=1e-6)),original_triangle_indices_exact=True,new_AO_explicitly_neutral=True,world_bounds_of_new_geometry=[(v[len(old['vertices']):].min(0)+[-.33,2.52,-2.782]).tolist(),(v[len(old['vertices']):].max(0)+[-.33,2.52,-2.782]).tolist()],not_tested=['unintended intersections','full control sweeps','doors and mechanisms','damage and repair','LOD transitions','fresh AO','gameplay and VR'])
    (OUT/'waterglass-v3-export-checks.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
