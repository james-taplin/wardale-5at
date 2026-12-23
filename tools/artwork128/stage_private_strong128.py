from pathlib import Path
import json,hashlib,shutil,sys,zlib
R=Path(r'B:\GitHub repo\ccl_5AT');sys.path.insert(0,str(R/'tools/asset_reader'));import UnityPy
source=R/'build_out/private_test128_20261026/Wardale 5AT';out=R/'build_out/private_test128_strong_20261026';assert not out.exists();out.mkdir();package=out/'Wardale 5AT';shutil.copytree(source,package)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(source/'ccl_bundle')=='66a8d3c314f2c070111dbebea172b238aa4a4186b632bc4bb38ba2b5a24cb835'
receipt=json.loads((R/'build_out/artwork128_ao_full_review/candidate-receipt.json').read_text());targets=set(receipt['materials'])
e=UnityPy.load(str(source/'ccl_bundle'));before={o.path_id:o.get_raw_data()for o in e.objects};changed=[]
for obj in e.objects:
 if obj.path_id not in targets:continue
 assert obj.type.name=='Material';t=obj.read_typetree();floats=t['m_SavedProperties']['m_Floats'];props=dict(floats);assert abs(props['_GeometryAOStrength']-.7)<1e-6
 t['m_SavedProperties']['m_Floats']=[(key,1.0 if key=='_GeometryAOStrength'else value)for key,value in floats];obj.save_typetree(t);changed.append(obj.path_id)
assert set(changed)==targets
file=package/'ccl_bundle';file.write_bytes(next(iter(e.files.values())).save(packer=(67,65)));del e
v=UnityPy.load(str(file));objs={o.path_id:o for o in v.objects};assert set(objs)==set(before)
for pid,old in before.items():
 new=objs[pid].get_raw_data()
 if pid not in targets:assert new==old,('Unrelated object changed',pid)
 else:
  t=objs[pid].read_typetree();assert dict(t['m_SavedProperties']['m_Floats'])['_GeometryAOStrength']==1.0
  t['m_SavedProperties']['m_Floats']=[(k,.699999988079071 if k=='_GeometryAOStrength'else val)for k,val in t['m_SavedProperties']['m_Floats']]
  # save_typetree returns the edited serialization. get_raw_data still reads
  # the original backing stream until the whole bundle is saved/reloaded.
  obj=objs[pid];assert obj.save_typetree(t)==old,('More than strength changed',pid)
# Reload unmodified saved strong file to compute its real native CRC.
v=UnityPy.load(str(file));crc=0
for f in next(iter(v.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader')else f.bytes,crc)
info=json.loads((package/'Info.json').read_text());info['Version']='1.0.2-test128-strong';info['DisplayName']='Wardale 5AT - Private Test 128 - Strong AO';(package/'Info.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
for name in ['README.txt','PRIVATE_TEST_NOTES.txt','CHANGELOG.txt']:
 p=package/name;s=p.read_text(encoding='utf-8');s=s.replace('PRIVATE TEST 128','PRIVATE TEST 128 - STRONG AO',1).replace('The model uses Normal geometry AO at strength 0.7','The model uses Strong geometry AO at strength 1.0').replace('Off and Strong comparisons are in the 3D viewer rather than an in-game setting','Off Normal and Strong comparisons are in the 3D viewer rather than an in-game setting').replace('fresh geometry AO with normal strength 0.7','fresh geometry AO with strong strength 1.0');p.write_text(s,encoding='utf-8')
result=dict(status='strength_only_derivative_requires_native_smoke',candidate=str(file),candidate_sha256=sha(file),candidate_crc=crc,baseline=str(source/'ccl_bundle'),baseline_sha256=sha(source/'ccl_bundle'),strength=1.0,changed_material_ids=sorted(targets),all_other_objects_byte_exact=True,all_maps_meshes_animations_physics_and_runtime_byte_exact=True,modified_property_only='_GeometryAOStrength',package_version=info['Version'])
(out/'candidate-receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result),flush=True)
