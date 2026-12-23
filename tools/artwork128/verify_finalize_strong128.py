from pathlib import Path
import sys,json,hashlib,copy,zlib
R=Path(r'B:\GitHub repo\ccl_5AT');sys.path.insert(0,str(R/'tools/asset_reader'));import UnityPy
source=R/'build_out/private_test128_20261026/Wardale 5AT';out=R/'build_out/private_test128_strong_20261026';package=out/'Wardale 5AT';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=UnityPy.load(str(source/'ccl_bundle'));b=UnityPy.load(str(package/'ccl_bundle'));oa={x.path_id:x for x in a.objects};ob={x.path_id:x for x in b.objects};targets=set(json.loads((R/'build_out/artwork128_ao_full_review/candidate-receipt.json').read_text())['materials']);assert set(oa)==set(ob)
for pid,x in oa.items():
 if pid not in targets:assert x.get_raw_data()==ob[pid].get_raw_data(),pid
 else:
  old=x.read_typetree();new=ob[pid].read_typetree();assert dict(new['m_SavedProperties']['m_Floats'])['_GeometryAOStrength']==1.0
  expected=copy.deepcopy(old);expected['m_SavedProperties']['m_Floats']=[(k,1.0 if k=='_GeometryAOStrength'else v)for k,v in expected['m_SavedProperties']['m_Floats']]
  assert expected==new,('Other property changed',pid)
  assert x.save_typetree(expected)==ob[pid].get_raw_data(),('Unexpected serialized difference',pid)
crc=0
for f in next(iter(b.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader')else f.bytes,crc)
info=json.loads((package/'Info.json').read_text());info['Version']='1.0.2-test128-strong';info['DisplayName']='Wardale 5AT - Private Test 128 - Strong AO';(package/'Info.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
for name in ['README.txt','PRIVATE_TEST_NOTES.txt','CHANGELOG.txt']:
 p=package/name;s=p.read_text(encoding='utf-8');s=s.replace('PRIVATE TEST 128','PRIVATE TEST 128 - STRONG AO',1).replace('The model uses Normal geometry AO at strength 0.7','The model uses Strong geometry AO at strength 1.0').replace('Off and Strong comparisons are in the 3D viewer rather than an in-game setting','Off Normal and Strong comparisons are in the 3D viewer rather than an in-game setting').replace('fresh geometry AO with normal strength 0.7','fresh geometry AO with strong strength 1.0');p.write_text(s,encoding='utf-8')
result=dict(status='strength_only_derivative_requires_native_smoke',candidate=str(package/'ccl_bundle'),candidate_sha256=sha(package/'ccl_bundle'),candidate_crc=crc,baseline=str(source/'ccl_bundle'),baseline_sha256=sha(source/'ccl_bundle'),strength=1.0,changed_material_ids=sorted(targets),all_other_objects_byte_exact=True,all_maps_meshes_animations_physics_and_runtime_byte_exact=True,modified_property_only='_GeometryAOStrength',package_version=info['Version'])
(out/'candidate-receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print('VERIFIED strength-only material changes',len(targets),'SHA',result['candidate_sha256'],'CRC',crc,flush=True)
