from pathlib import Path
import json,hashlib,zipfile,shutil
R=Path(r'B:\GitHub repo\ccl_5AT');S=R/'build_out/polish130_complete/Wardale 5AT';P=R/'build_out/private_test130_zip/Wardale 5AT';D=Path(r'B:\GitHub repo\ccl_5AT\deliveries\5AT Private Test 130');Z=D/'Wardale 5AT - Private Test 130 - Strong AO.zip'
PIN='5710effa0d33b945603919bf364c3775e16c30e5585ad8830ed0e848d7cafb0b'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
assert sha(S/'ccl_bundle')==PIN
assert sha(Path(r'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT\ccl_bundle'))==PIN
assert not P.exists()and not D.exists(),'Preserve existing delivery'
shutil.copytree(S,P);D.mkdir()
info=json.loads((P/'Info.json').read_text(encoding='utf-8-sig'));assert info['Id']=='PROTO5AT'and info['Version']=='1.0.4-test130-strong';assert(P/info['AssemblyName']).is_file()
notes='''WARDALE 5AT - PRIVATE TEST 130 - STRONG AO
27 October 2026 - for James's testing; not a public release.

This is the same model bundle already installed as1.0.4-test130-strong.
Close Derail Valley, install this ZIP through Unity Mod Manager, then restart.
It replaces the existing PROTO5AT mod using the same canonical identity.
Includes the locomotive/tender, built-in paints and existing paint loader.
Existing optional4K livery packs can remain installed; they have not changed.

Changes: corrected water-glass/backhead contact faces; removed cab floor
panel overlaps at all three LODs and rebaked the affected floor AO; added
dark-grey backings behind all six rear lenses matching the front material.
Strong geometry AO remains1.0. Existing controls, colliders and repaired
explosion serialization are retained. Seat restoration remains separate.

Native CCL import, exported controls/gauges/emission, static visual and browser
checks passed. Live driving and VR remain for testing.

Bundle SHA256:
'''+PIN+'\n'
(P/'PRIVATE_TEST_NOTES.txt').write_text(notes,encoding='utf-8')
readme=(P/'README.txt').read_text(encoding='utf-8-sig');(P/'README.txt').write_text(notes+'\n--- Original project README ---\n'+readme,encoding='utf-8')
files=sorted(p for p in P.rglob('*')if p.is_file());assert not any(p.suffix.lower()in {'.zip','.7z','.rar','.pdb','.py','.cs'}for p in files)
with zipfile.ZipFile(Z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
 for p in files:z.write(p,('Wardale 5AT/'+p.relative_to(P).as_posix()))
manifest=[]
with zipfile.ZipFile(Z)as z:
 assert z.testzip()is None
 assert len(z.namelist())==len(set(n.lower()for n in z.namelist()))==len(files)
 assert len([n for n in z.namelist()if n.endswith('/Info.json')])==1
 for p in files:
  rel=p.relative_to(P).as_posix();h=hashlib.sha256()
  with z.open('Wardale 5AT/'+rel)as f:
   for b in iter(lambda:f.read(1048576),b''):h.update(b)
  assert h.hexdigest()==sha(p)
  if rel not in {'README.txt','PRIVATE_TEST_NOTES.txt'}:assert sha(p)==sha(S/rel)
  manifest.append(dict(path=rel,sha256=h.hexdigest(),bytes=p.stat().st_size))
r=dict(status='private_test_zip_verified',zip=str(Z),zip_sha256=sha(Z),zip_bytes=Z.stat().st_size,bundle_sha256=PIN,version=info['Version'],files=manifest,public_release=False)
(D/'ZIP-VERIFICATION.json').write_text(json.dumps(r,indent=2));(R/'reference/cp130_zfight/final/private-zip.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items()if k!='files'},indent=2))
