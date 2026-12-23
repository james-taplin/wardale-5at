from pathlib import Path
import json,zipfile,shutil,hashlib
R=Path(__file__).resolve().parents[2];SRC=R/'build_out/tender132_candidate/Wardale 5AT';STAGE=R/'build_out/release120';OUT=Path('B:/GitHub repo/ccl_5AT/deliveries/5AT Nexus Release 1.2')
PIN='ce05a5e7861fa44bda92aede2d23fc7268f8d301d8ab180be2c724b5af2b5bd8'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
assert not STAGE.exists() and not OUT.exists()
assert sha(SRC/'ccl_bundle')==PIN
proof=R/'reference/cp132_tender'
review=json.loads((proof/'independent-review.json').read_text());assert review['status']=='passed' and review['candidate_sha256']==PIN
assert json.loads((proof/'serialization-native-final/serialization-checks.json').read_text())['status']=='passed_exact_CCL_custom_serialization_with_negative_control'
for name in ['inspection-native','yaw_positive_LOD0','yaw_negative_LOD1','straight_LOD2']:
 assert not json.loads((proof/name/'native-pilot.json').read_text())['exception']
dest=STAGE/'Wardale 5AT'
for p in SRC.rglob('*'):
 if not p.is_file() or p.name in {'PRIVATE_TEST_NOTES.txt','PART2_TEST_NOTES.txt'}:continue
 assert p.suffix.lower() not in {'.zip','.7z','.rar','.cache','.py','.cs','.pdb'}
 q=dest/p.relative_to(SRC);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
info=json.loads((dest/'Info.json').read_text(encoding='utf-8-sig'));assert info['Id']=='PROTO5AT';info.update(Version='1.2',DisplayName='Wardale 5AT');(dest/'Info.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
changes='''WARDALE 5AT 1.2

changes from 1.1

reworked tender bogie sideframes with flanged edges and lightening openings
secondary springs visible through the relieved frame webs
built up centre bolsters and detailed bearing flanges
separate body mounted saddles above both bogie pivots
existing loco chassis materials reused throughout
native bogie articulation wheel positions brakes and physics retained
all three lods and destroyed state registrations updated
existing paints skins sounds and strong ao retained

'''
old=(dest/'CHANGELOG.txt').read_text(encoding='utf-8-sig');(dest/'CHANGELOG.txt').write_text(changes+'--- earlier changes ---\n\n'+old,encoding='utf-8')
text=(dest/'README.txt').read_text(encoding='utf-8-sig');text='WARDALE 5AT 1.2\n'+text.split('\n',1)[1]
text=text.replace('VERSION 1.1\nSee CHANGELOG.txt for changes from 1.0.1-beta.','VERSION 1.2\nSee CHANGELOG.txt for the tender structure refinement and earlier changes.')
text=text.replace('The separate Artwork Concept Liveries 4K pack contains two additional finishes.','The separate Artwork Concept Liveries 4K pack contains two additional finishes\nand remains compatible without an update.')
text+='''
TENDER STRUCTURE IN 1.2
Flanged and relieved bogie frames expose the secondary springs. The centre
bolsters and bearing flanges turn with the native bogies; the new support
saddles remain attached to the body. These are visual refinements using the
existing chassis finish, with no suspension or braking physics change.
Existing Strong AO is retained. The added geometry has neutral AO sampling;
no fresh self or contact AO bake is included for these additions.
'''
(dest/'README.txt').write_text(text,encoding='utf-8')
OUT.mkdir();archive=OUT/'Wardale 5AT 1.2.zip';files=sorted(p for p in dest.rglob('*') if p.is_file());manifest=[]
for p in files:
 rel=p.relative_to(dest).as_posix()
 if rel not in {'Info.json','README.txt','CHANGELOG.txt'}:assert sha(p)==sha(SRC/rel),rel
 if p.suffix.lower()=='.txt':assert 'PRIVATE TEST' not in p.read_text(encoding='utf-8-sig').upper(),rel
 manifest.append(dict(path=rel,bytes=p.stat().st_size,sha256=sha(p)))
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in files:z.write(p,'Wardale 5AT/'+p.relative_to(dest).as_posix())
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 assert len(z.namelist())==len(set(s.lower() for s in z.namelist()))==len(files)
 assert {p.split('/')[0] for p in z.namelist()}=={'Wardale 5AT'}
 assert len([p for p in z.namelist() if p.endswith('/Info.json')])==1
 assert json.loads(z.read('Wardale 5AT/Info.json'))['Version']=='1.2'
 assert 'Wardale 5AT/'+info['AssemblyName'] in z.namelist()
 for row in manifest:
  h=hashlib.sha256()
  with z.open('Wardale 5AT/'+row['path']) as f:
   for b in iter(lambda:f.read(1048576),b''):h.update(b)
  assert h.hexdigest()==row['sha256'],row['path']
result=dict(status='verified_nexus_umm_release',version='1.2',zip=str(archive),bytes=archive.stat().st_size,sha256=sha(archive),bundle_sha256=PIN,runtime_sha256=sha(dest/'Wardale5ATPaints.dll'),user_visual_approval=True,installed_game_unchanged=True,skin_pack_unchanged=True,files=manifest)
for p in [STAGE/'package-verification.json',OUT/'PACKAGE_VERIFICATION.json']:p.write_text(json.dumps(result,indent=2),encoding='utf-8')
(OUT/'SHA256SUMS.txt').write_text(result['sha256']+'  '+archive.name+'\n',encoding='utf-8');(OUT/'Changelog 1.2.txt').write_text(changes,encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='files'},indent=2))
