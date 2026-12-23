from pathlib import Path
import json,hashlib,shutil,zipfile
from PIL import Image
R=Path(r'B:\GitHub repo\ccl_5AT')
OUT=R/'build_out/private_test128_20261026'
DELIVERY=Path(r'B:\GitHub repo\ccl_5AT\deliveries\5AT Private Test 128')
MAIN=R/'build_out/artwork128_ao_full_review/Wardale 5AT'
SKINS=R/'build_out/artwork128_palette_lining/5AT_Artwork_Concept_Liveries_4K'
EXPECTED='66a8d3c314f2c070111dbebea172b238aa4a4186b632bc4bb38ba2b5a24cb835'
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
assert digest(MAIN/'ccl_bundle')==EXPECTED
assert not OUT.exists() and not DELIVERY.exists(),'Private output already exists; preserve it'
OUT.mkdir();DELIVERY.mkdir()
common='''PRIVATE TEST 128 - 26 OCTOBER 2026
For James's own installation and testing only - not a public release

Close Derail Valley and install both ZIPs directly through Unity Mod Manager
They retain their existing IDs and replace the corresponding installed mods
Fully restart the game after installation
The main ZIP includes the model both built-in 2K paints and the existing paint loader
No separate Builtin Paints companion is needed
The 4K ZIP requires Skin Manager and this matching main test model
It adds Royal Blue and White Line as matching engine and tender themes
Select the same theme on both vehicles

The model uses Normal geometry AO at strength 0.7
Off and Strong comparisons are in the 3D viewer rather than an in-game setting
No new DLL shader or dependency has been added for AO
The existing paint loader DLL is included unchanged

Suggested checks
Spawn a fresh locomotive and tender for the initial geometry and repaint test
Repaint through both built-ins and both new 4K themes checking doors and hatches
Inspect the front lining yellow nose black DVRT finish and dark inner surfaces
Check cab and running-gear AO in daylight and at night and while moving
Check near and distant views and your normal startup braking and servicing

Known review limits
Fine legacy colour-overlay edges remain on the nose and side swoosh
Exterior and distant AO are restrained and distant mips fade
A future panel-line geometry pass has not been implemented
The AO textures add about 160 MiB GPU memory compared with the prior maps
Live performance VR save/load and weather-volume acceptance remain for testing
The isolated stock-shader reference comparison retains small unresolved gear-edge differences
The corrected previous-model versus new-model AO-off comparison is near identical

Neither ZIP was installed automatically and no public download was replaced
'''
records=[]
for source,name,archive,kind in [
 (MAIN,'Wardale 5AT','Wardale 5AT - Private Test 128.zip','model and built-in paints'),
 (SKINS,'5AT_Artwork_Concept_Liveries_4K','Wardale 5AT Artwork Liveries 4K - Private Test 128.zip','two 4K Skin Manager liveries')]:
 package=OUT/name;shutil.copytree(source,package)
 info=json.loads((package/'Info.json').read_text(encoding='utf-8-sig'))
 info['Version']='1.0.2-test128';info['DisplayName']+=' - Private Test 128'
 (package/'Info.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
 readme=(package/'README.txt').read_text(encoding='utf-8-sig')
 lines=readme.splitlines();lines[0]=('WARDALE 5AT' if source==MAIN else '5AT ARTWORK CONCEPT LIVERIES 4K')+' - PRIVATE TEST 128'
 if source==SKINS:lines=[l for l in lines if not l.startswith('See validation.json outside')]
 (package/'README.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
 (package/'PRIVATE_TEST_NOTES.txt').write_text(common,encoding='utf-8')
 if source==MAIN:
  (package/'CHANGELOG.txt').write_text('''PRIVATE TEST 128 - NOT FOR PUBLIC RELEASE

artwork model refinements and front sweep
refined casings controls cubby and native lamp presentation
tender only charging ports
rehabilitated built in front paint and restored dirty DVRT weathering
fresh geometry AO with normal strength 0.7
original controls physics sounds and paint loader retained

Separate paired 4K pack
DVRT New blue and yellow pigments on both concepts
Royal Blue orange lining follows the physical groove
White Line lettering antialiasing retained

Known geometry and live testing limits are in PRIVATE_TEST_NOTES.txt
''',encoding='utf-8')
 changed={'Info.json','README.txt','CHANGELOG.txt'} if source==MAIN else {'Info.json','README.txt'}
 preserved=[]
 for p in source.rglob('*'):
  if p.is_file()and p.relative_to(source).as_posix()not in changed:
   rel=p.relative_to(source);assert digest(p)==digest(package/rel),rel;preserved.append(rel.as_posix())
 if source==MAIN:
  assert digest(package/'ccl_bundle')==EXPECTED
  assert (package/info['AssemblyName']).is_file()
  assert {p.name for p in (package/'BuiltinPaints').iterdir()}=={'DVRT_engine','DVRT_tender','DVRT_New_engine','DVRT_New_tender','Null_engine','Null_tender'}
 else:
  assert len(list(package.glob('*/skin.json')))==4
  for p in package.glob('*/*.png'):
   with Image.open(p)as image:assert image.size==(4096,4096),(p,image.size)
 files=sorted(p for p in package.rglob('*')if p.is_file());assert not any(p.suffix.lower()in {'.zip','.7z','.rar','.pdb','.py','.cs'}for p in files)
 target=DELIVERY/archive
 with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for p in files:z.write(p,(Path(name)/p.relative_to(package)).as_posix())
 with zipfile.ZipFile(target)as z:
  assert z.testzip()is None
  assert len({n.lower()for n in z.namelist()})==len(z.namelist())
  assert all(n.startswith(name+'/')and'..'not in Path(n).parts for n in z.namelist())
  assert len([n for n in z.namelist()if n.endswith('/Info.json')])==1
  for p in files:
   n=(Path(name)/p.relative_to(package)).as_posix();h=hashlib.sha256()
   with z.open(n)as f:
    for b in iter(lambda:f.read(1048576),b''):h.update(b)
   assert h.hexdigest()==digest(p),n
  archived_info=json.loads(z.read(name+'/Info.json'))
  assert archived_info['Id']==info['Id']and archived_info['Version']=='1.0.2-test128'
 records.append(dict(path=str(target),kind=kind,bytes=target.stat().st_size,sha256=digest(target),mod_id=info['Id'],version=info['Version'],files=len(files),preserved_source_payload_files=len(preserved),crc_and_every_member_sha_verified=True,umm_single_top_folder=True,nested_archives=False))
 print('PACKAGED',archive,round(target.stat().st_size/1048576,1),'MiB',flush=True)
report=dict(status='private_test_packages_verified_not_installed',public_release=False,model_bundle_sha256=EXPECTED,packages=records)
(DELIVERY/'package-verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
(OUT/'package-verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
(DELIVERY/'READ ME - Private Test.txt').write_text(common,encoding='utf-8')
(DELIVERY/'SHA256SUMS.txt').write_text(''.join(x['sha256']+'  '+Path(x['path']).name+'\n'for x in records),encoding='utf-8')
print(json.dumps(report),flush=True)
