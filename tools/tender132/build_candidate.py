from pathlib import Path
import sys,json,copy,shutil,hashlib,zlib,numpy as np
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'tools/polish129'),str(R/'tools/artwork124')]
from refine_bogies import Stage,apply
from fixed_supports import add_fixed_supports
from repair_explosion_groups import serialization_snapshot
from author_core import UnityPy,MeshHandler,EndianBinaryReader
SRC=R/'build_out/release110_and_artwork100/Wardale 5AT';OUT=R/'build_out/tender132_candidate';P=R/'reference/cp132_tender'
assert not OUT.exists()
stage=Stage(SRC);old_count={i:len(stage.decode(i)[2][0]) for i in [-3900633039743008174,-3403955206698146396,-544036569605709373,7752450813387294502,3249908389620782780,-1263777071055622792]}
apply(stage);print('Bogies rebuilt',flush=True)
rows=json.loads((P/'current-structure.json').read_text())
for mid,start in old_count.items():
 row=next(r for r in rows if r['mesh_id']==mid);selector=3 if 'LOD2' in row['path'] else 2 if 'LOD1' in row['path'] else 1
 obj,h,a,f=stage.decode(mid);d=obj.read_typetree();ch=d['m_VertexData']['m_Channels'][6];assert ch['dimension']==3 and ch['format']==0
 stream=h.get_streams(h.src.m_VertexData.m_Channels,len(a[0]))[ch['stream']];raw=bytearray(d['m_VertexData']['m_DataSize'])
 for k in range(start,len(a[0])):
  off=stream.offset+k*stream.stride+ch['offset'];raw[off:off+12]=np.array([1,1,selector],dtype='<f4').tobytes()
 d['m_VertexData']['m_DataSize']=bytes(raw);b=obj.save_typetree(d);obj.reader=EndianBinaryReader(b,endian=obj.reader.endian);obj.byte_start=0;obj.byte_size=len(b)
fixed=add_fixed_supports(stage);print('Fixed saddles integrated',flush=True)
allowed=set(old_count)|set(fixed['changed_ids']);added=set(fixed['added_ids'])
shutil.copytree(SRC,OUT/'Wardale 5AT');dest=OUT/'Wardale 5AT/ccl_bundle';dest.write_bytes(next(iter(stage.e.files.values())).save(packer='lz4'))
reload=UnityPy.load(str(dest));objects={o.path_id:o for o in reload.objects};assert set(objects)==set(stage.before)|added
for i,h in stage.before.items():
 if i not in allowed:assert hashlib.sha256(objects[i].get_raw_data()).hexdigest()==h,i
audit=[]
for mid in list(old_count)+[row['mesh_id'] for row in fixed['rows']]:
 h=MeshHandler(objects[mid].read());h.process();v=np.asarray(h.m_Vertices);n=np.asarray(h.m_Normals);ta=np.asarray(h.m_Tangents);uv=np.asarray(h.m_UV2);f=np.concatenate([np.asarray(a).reshape(-1,3) for a in h.get_triangles()]);ix=np.unique(f)
 assert all(np.isfinite(a).all() for a in [v[ix],n[ix],ta[ix],uv[ix]])
 area=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1);assert np.all(area>1e-12),(mid,'degenerate')
 start=old_count.get(mid,0);assert np.all(uv[start:,:2]==1)
 audit.append(dict(mesh=mid,vertices=len(v),triangles=len(f),new_vertices=len(v)-start,neutral_AO_selector=sorted(set(uv[start:,2].tolist()))))
crc=0
for f in next(iter(reload.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader') else f.bytes,crc)
sha=hashlib.sha256(dest.read_bytes()).hexdigest();report=dict(status='geometry_and_scope_checks_passed_native_validation_pending',candidate=str(dest),candidate_sha256=sha,candidate_crc=crc,baseline=str(SRC/'ccl_bundle'),baseline_sha256=hashlib.sha256((SRC/'ccl_bundle').read_bytes()).hexdigest(),changed_existing=sorted(allowed),added=sorted(added),protected_objects=len(stage.before)-len(allowed),bogie_edits=stage.edits,fixed_supports=fixed,mesh_audit=audit,all_existing_materials_textures_controls_colliders_physics_runtime_unchanged=True,AO='Existing Strong maps unchanged. Additions sample neutral clamp-edge white through mip10. No new bake; far mip averaging limitation.')
(OUT/'candidate-receipt.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
snap=json.loads((R/'build_out/firing131_candidate/serialization-snapshot.json').read_text());snap['candidate_sha256']=sha;snap['candidate']=serialization_snapshot(objects);(OUT/'serialization-snapshot.json').write_text(json.dumps(snap,indent=2),encoding='utf-8')
shutil.copy2(R/'build_out/firing131_candidate/gpu-sample-points.json',OUT/'gpu-sample-points.json')
info=json.loads((OUT/'Wardale 5AT/Info.json').read_text(encoding='utf-8-sig'));info.update(Version='1.1.1-test132',DisplayName='Wardale 5AT - Tender Structure Test 132');(OUT/'Wardale 5AT/Info.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
(P/'geometry-scope-audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(dict(sha256=sha,crc=crc,protected=report['protected_objects'],new_objects=len(added),mesh_audit=audit),indent=2),flush=True)
