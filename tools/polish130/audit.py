from pathlib import Path
import sys,json,ast,hashlib,numpy as np
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools/polish129'));from author_core import *
proof=R/'reference/cp130_zfight';rr=json.loads((proof/'repair-receipt.json').read_text());s=Stage(R/'build_out/polish129_ao_final/Wardale 5AT');e=UnityPy.load(str(R/'build_out/polish130_zfight/Wardale 5AT/ccl_bundle'));o={x.path_id:x for x in e.objects};checks=[]
for edit in rr['edits']:
 mid=edit['mesh_id'];before=s.o[mid].read_typetree();after=o[mid].read_typetree();ar=before['m_VertexData'].pop('m_DataSize');br=after['m_VertexData'].pop('m_DataSize');assert before==after
 _,h,a,parts=s.decode(mid);hh=MeshHandler(o[mid].read());hh.process();ch=before['m_VertexData']['m_Channels'][0];st=h.get_streams(h.src.m_VertexData.m_Channels,len(a[0]))[ch['stream']];original=np.frombuffer(bytes(ar),dtype='u1');changed=np.frombuffer(bytes(br),dtype='u1');allowed=np.zeros(len(original),bool)
 for k in range(len(a[0])):start=st.offset+k*st.stride+ch['offset'];allowed[start:start+12]=True
 assert np.array_equal(original[~allowed],changed[~allowed]);v=np.array(hh.m_Vertices);f=np.concatenate(parts);assert np.isfinite(v).all();assert np.all(np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)>1e-12)
 checks.append(dict(mesh_id=mid,only_position_bytes_changed=True,indices_normals_UVs_tangents_bounds_exact=True,no_collapsed_triangles=True))
# Re-evaluate intersection on exported coordinates rather than in-memory edits.
ns={'np':np};tree=ast.parse((R/'tools/polish130/repair.py').read_text(encoding='utf-8-sig'));exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)],type_ignores=[]),'overlap-functions','exec'),ns);floors={};mounts=[]
for row in s.rows:
 if not('/cab_shell/'in row['path']or('/Water glass enclosure 'in row['path']and'/native_state_slot_0_'in row['path'])):continue
 mid=s.o[row['mesh_filter_id']].read_typetree()['m_Mesh']['m_PathID'];h=MeshHandler(o[mid].read());h.process();m=np.array(row['matrix']);v=np.array(h.m_Vertices)@m[:3,:3].T+m[:3,3];f=np.concatenate([np.array(x).reshape(-1,3)for x in h.get_triangles()]);q=v[f]
 if '/cab_shell/'in row['path']:
  lod=2 if'/Visual LOD2/'in row['path']else 1 if'/Visual LOD1/'in row['path']else 0;mask=np.max(abs(q[:,:,1]-1.4),axis=1)<2e-6;floors.setdefault(lod,[]).extend(q[mask][:,:,[0,2]])
 else:
  cap=(np.max(abs(q[:,:,2]+2.734),axis=1)<2e-6);assert cap.sum()==32
  bad=(np.max(abs(q[:,:,2]+2.73),axis=1)<2e-6);assert not bad.any();mounts.append(dict(mesh_id=mid,front_cap_triangles=int(cap.sum()),old_coplanar_faces=int(bad.sum()),clearance_m=.004))
areas={str(k):ns['overlap'](v)for k,v in floors.items()};assert all(a<1e-8 for a in areas.values())
result=dict(status='passed_exported_position_only_and_overlap_regression',candidate_sha256=rr['candidate_sha256'],meshes=checks,exported_floor_overlap_m2=areas,water_mounts=mounts);(proof/'exported-audit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
