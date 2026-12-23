from pathlib import Path
import sys,json,shutil,hashlib,zlib,copy
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools/asset_reader'));import UnityPy
src=R/'build_out/polish130_complete';out=R/'build_out/firing131_candidate'
assert not out.exists()
p=src/'Wardale 5AT/ccl_bundle';assert hashlib.sha256(p.read_bytes()).hexdigest()=='5710effa0d33b945603919bf364c3775e16c30e5585ad8830ed0e848d7cafb0b'
e=UnityPy.load(str(p));o={x.path_id:x for x in e.objects};before={i:x.get_raw_data() for i,x in o.items()}
t=o[2250162930061224010].read_typetree();assert t['audioMixGroup']==12 and len(t['layers'])==2
changed=[];details=[]
for layer in t['layers']:
 d=o[layer['m_PathID']].read_typetree();sid=d['source']['m_PathID'];s=o[sid].read_typetree()
 assert abs(s['MinDistance']-5)<1e-6 and s['MaxDistance']==500,s.keys()
 s['MinDistance']=20.;s['MaxDistance']=1500.;o[sid].save_typetree(s);changed.append(sid)
 details.append(dict(id=sid,name=d.get('name'),old_min_m=5,new_min_m=20,old_max_m=500,new_max_m=1500))
shutil.copytree(src,out);dest=out/'Wardale 5AT/ccl_bundle';dest.write_bytes(next(iter(e.files.values())).save(packer=(67,65)))
v=UnityPy.load(str(dest));new={x.path_id:x for x in v.objects};assert set(new)==set(o)
assert {i for i in o if before[i]!=new[i].get_raw_data()}==set(changed)
for i in changed:
 a=o[i].read_typetree();b=new[i].read_typetree();assert b['MinDistance']==20 and b['MaxDistance']==1500
 baseline=UnityPy.load(str(p));old=next(x for x in baseline.objects if x.path_id==i).read_typetree()
 for k in old:
  if k not in ('MinDistance','MaxDistance'):assert old[k]==b[k],k
crc=0
for f in next(iter(v.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader')else f.bytes,crc)
sha=hashlib.sha256(dest.read_bytes()).hexdigest()
receipt=json.loads((out/'candidate-receipt.json').read_text());receipt.update(candidate=str(dest),candidate_sha256=sha,candidate_crc=crc,baseline=str(p),baseline_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
(out/'candidate-receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
snap=json.loads((out/'serialization-snapshot.json').read_text());snap['candidate_sha256']=sha;(out/'serialization-snapshot.json').write_text(json.dumps(snap,indent=2),encoding='utf-8')
mod=out/'Wardale 5AT';shutil.copy2(R/'runtime/build131/Wardale5ATPaints.dll',mod/'Wardale5ATPaints.dll')
info=json.loads((mod/'Info.json').read_text(encoding='utf-8-sig'));info['Version']='1.0.5-test131-strong';info['DisplayName']='Wardale 5AT - Private Test 131 - Strong AO';(mod/'Info.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
report=dict(bundle_sha256=sha,crc=crc,changed_objects=details,unchanged_objects=len(o)-2,all_geometry_AO_materials_controls_physics_and_clips_byte_exact=True,runtime_sha256=hashlib.sha256((mod/'Wardale5ATPaints.dll').read_bytes()).hexdigest(),installed=False,public_zip_changed=False)
(R/'reference/cp131_firing/stage.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
