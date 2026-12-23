from pathlib import Path
import json,hashlib,shutil,zipfile
from PIL import Image
R=Path(__file__).resolve().parents[2]
GAME=Path('B:/SteamLibrary/steamapps/common/Derail Valley/Mods')
BASE=R/'build_out/firing131_candidate/Wardale 5AT'
SKIN=R/'build_out/private_test128_20261026/5AT_Artwork_Concept_Liveries_4K'
STAGE=R/'build_out/release110_and_artwork100'
DELIVERY=Path('B:/GitHub repo/ccl_5AT/deliveries/5AT Nexus Release 1.1')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
assert not STAGE.exists() and not DELIVERY.exists()
assert sha(BASE/'ccl_bundle')==sha(GAME/'PROTO 5AT/ccl_bundle')=='2ff612aaffc8c7266289c559a2229e47485066afe36364191833607a0c4a21b8'
assert sha(BASE/'Wardale5ATPaints.dll')==sha(GAME/'PROTO 5AT/Wardale5ATPaints.dll')=='e9941d6570d6d691523a5b160063909b04f576321999e619d483a7f7c9f48d0f'
MAIN=STAGE/'Wardale 5AT';PAINT=STAGE/'5AT_Artwork_Concept_Liveries_4K'
def clean_copy(src,dst):
 for p in src.rglob('*'):
  if not p.is_file() or p.name in {'PRIVATE_TEST_NOTES.txt','PART2_TEST_NOTES.txt'} or p.suffix.lower() in {'.cache','.zip','.py','.cs','.pdb'}:continue
  q=dst/p.relative_to(src);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
clean_copy(BASE,MAIN);clean_copy(SKIN,PAINT);DELIVERY.mkdir()
info=json.loads((MAIN/'Info.json').read_text(encoding='utf-8-sig'));info.update(Version='1.1',DisplayName='Wardale 5AT');(MAIN/'Info.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
info=json.loads((PAINT/'Info.json').read_text(encoding='utf-8-sig'));info.update(Version='1.0',DisplayName='5AT Artwork Concept Liveries 4K',Requirements=['SkinManagerMod','DVCustomCarLoader','PROTO5AT-1.1']);(PAINT/'Info.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
changelog='''WARDALE 5AT 1.1

changes from 1.0.1 beta

reworked swept front end and rounded smokebox front
paired elongated boiler casings with smoother boiler joins
additional lower cutouts on both wind deflectors
refined pipework handrails fittings and cab details
refined handwheels and controls with existing operation retained
rear door window restored with fitted seal
tender cubby light and cab switch powered by main
working tender water gauge and clearer cubby labels
tender only battery charging ports
native dm3 front and rear lenses with dark silver backings
built in paints repaired for the revised model
restored weathered dvrt front finish
fresh strong geometry ao across cab body tender and running gear
corrected water glass contacts and cab floor overlaps
corrected explosion material registrations
louder whistle around the cab and at distance
hot relighting without fans when steam and actual draught are sufficient
shutdown diagnostics for burner fault investigation

both built in 2k paints and the integrated paint loader included
new royal blue and white line 4k liveries available as a separate skin manager pack
'''
(MAIN/'CHANGELOG.txt').write_text(changelog,encoding='utf-8')
readme=(MAIN/'README.txt').read_text(encoding='utf-8-sig')
readme='WARDALE 5AT 1.1\n'+readme.split('\n',1)[1]
readme=readme.replace('(the red isolator on the rear cabinet; it is the only electrical\n   switch)','(the red isolator on the rear cabinet)')
start=readme.index('If the fan is off or the tender master is closed,')
end=readme.index('\nAt a lockout,',start)
readme=readme[:start]+'''A cold start without the fan, or any start with the tender fuel master closed,
makes a bounded ten-second electrical attempt without admitting fuel. Fix the
cause before trying again. A hot restart can work with the fans off when the
ATOMISER has at least about 3 bar gauge of dry steam and actual combustion air
is sufficient. Speed alone does not guarantee adequate exhaust draught.
Once the main burner is established it can continue without fans if draught
and fuel/steam supply support it. Adjust firing to the available air.
Fully closing DAMPER chokes the oil flame even when the locomotive is moving.
Reopening it does not automatically relight: request a fresh BURNER start.
Close OIL FEED and ATOMISER for deliberate shutdown; close the tender FUEL
MASTER for complete fuel isolation.
''' +readme[end:]
readme=readme.replace('Use the native charging\nsockets below either cab side or behind the tender battery doors for charging.','Use the charging sockets behind the tender battery doors for charging.')
start=readme.index('CHANGES FROM 1.0-beta TO 1.0.1-beta')
end=readme.index('AUDIO AND BETA FEEDBACK',start)
readme=readme[:start]+'''VERSION 1.1
See CHANGELOG.txt for changes from 1.0.1-beta. Includes both built-in 2K paints,
the integrated paint loader, and Strong geometry ambient occlusion.
The separate Artwork Concept Liveries 4K pack contains two additional finishes.
The existing mod and skin identities are retained. Select the corresponding
theme for locomotive and tender separately when repainting.
The rear tender cubby has a water gauge and labelled fuel/handbrake controls.
Use the CUBBY switch beside the rear cab door for its downward-facing light;
MAIN must be on.

''' +readme[end:]
readme=readme.replace('AUDIO AND BETA FEEDBACK','AUDIO AND COMPATIBILITY')
start=readme.index('Please test both water glasses')
readme=readme[:start]+'''Use this locomotive with the current required dependencies. The optional Kss
brake mod and external skin packs are separate downloads. Realistic Firing
compatibility is not included. Desktop operation has been tested by the author;
the automated native checks do not constitute VR or every-mod compatibility
certification. Report issues with the version, reproduction steps and Player.log.
'''
(MAIN/'README.txt').write_text(readme,encoding='utf-8')
readme=(PAINT/'README.txt').read_text(encoding='utf-8-sig').replace('5AT ARTWORK CONCEPT LIVERIES 4K - PRIVATE TEST 128','5AT ARTWORK CONCEPT LIVERIES 4K 1.0').replace('Requires Skin Manager Custom Car Loader and Wardale 5AT with Layout 2 UVs\nDesigned alongside the 1.0.2-beta artwork model revision','Requires Skin Manager Custom Car Loader and Wardale 5AT 1.1 or newer')
(PAINT/'README.txt').write_text(readme,encoding='utf-8');(PAINT/'CHANGELOG.txt').write_text('1.0\n\nfirst release\nroyal blue with orange lining yellow wheels and white tender lettering\nwhite line with blue wheels white lining and yellow red edged lettering\nmatching locomotive and tender themes\n4k albedo normal metallic and smoothness maps\n',encoding='utf-8');shutil.copy2(MAIN/'UNLICENSE',PAINT/'UNLICENSE')
results=[]
for folder,name,version,original in [(MAIN,'Wardale 5AT 1.1.zip','1.1',BASE),(PAINT,'Wardale 5AT Artwork Liveries 4K 1.0.zip','1.0',SKIN)]:
 files=sorted(p for p in folder.rglob('*') if p.is_file());manifest=[]
 for p in files:
  rel=p.relative_to(folder).as_posix()
  assert p.suffix.lower() not in {'.zip','.7z','.rar','.cache','.py','.cs','.pdb'}
  if p.suffix.lower()=='.txt':assert 'PRIVATE TEST' not in p.read_text(encoding='utf-8-sig').upper(),rel
  if rel not in {'Info.json','README.txt','CHANGELOG.txt','UNLICENSE'}:
   assert sha(p)==sha(original/rel),rel
   if folder==PAINT:assert sha(p)==sha(GAME/'5AT_Artwork_Concept_Liveries_4K'/rel),rel
  if folder==PAINT and p.suffix.lower()=='.png':
   with Image.open(p) as im:assert im.size==(4096,4096),(rel,im.size)
  manifest.append(dict(path=rel,bytes=p.stat().st_size,sha256=sha(p)))
 zpath=DELIVERY/name
 with zipfile.ZipFile(zpath,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in files:z.write(p,folder.name+'/'+p.relative_to(folder).as_posix())
 with zipfile.ZipFile(zpath) as z:
  assert z.testzip() is None
  assert len(z.namelist())==len(set(n.lower() for n in z.namelist()))==len(files)
  assert {n.split('/')[0] for n in z.namelist()}=={folder.name}
  assert len([n for n in z.namelist() if n.endswith('/Info.json')])==1
  parsed=json.loads(z.read(folder.name+'/Info.json'));assert parsed['Version']==version
  if folder==MAIN:assert folder.name+'/'+parsed['AssemblyName'] in z.namelist()
  for row in manifest:
   h=hashlib.sha256()
   with z.open(folder.name+'/'+row['path']) as f:
    for b in iter(lambda:f.read(1048576),b''):h.update(b)
   assert h.hexdigest()==row['sha256']
 results.append(dict(zip=str(zpath),version=version,sha256=sha(zpath),bytes=zpath.stat().st_size,files=manifest))
receipt=dict(status='verified_nexus_umm_archives',public_release_authorized=True,user_live_test_accepted=True,installed_game_not_modified=True,archives=results)
(DELIVERY/'PACKAGE_VERIFICATION.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');(STAGE/'package-verification.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
(DELIVERY/'SHA256SUMS.txt').write_text(''.join(x['sha256']+'  '+Path(x['zip']).name+'\n' for x in results),encoding='utf-8')
shutil.copy2(MAIN/'CHANGELOG.txt',DELIVERY/'Loco 1.1 changelog.txt')
print(json.dumps([{k:v for k,v in x.items() if k!='files'} for x in results],indent=2))
