"""Package the checked native access candidate. No installation or upload."""
from pathlib import Path
import datetime,hashlib,json,re,shutil,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release097_access_safety';PACK=OUT/'Wardale 5AT'
PREVIOUS=ROOT/'build_out/release096_skin_damage'
FIXTURE=ROOT/'reference/cp67_access_safety/final_native_contract/checks.txt'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
audit=json.loads((OUT/'checks/preservation.json').read_text());assert audit['failures']==0
assert audit['candidate_sha256']==sha(PACK/'ccl_bundle')
assert 'TOTAL 1871 checks; 0 failures' in (OUT/'validation.txt').read_text()
assert 'warnings: 0' in (OUT/'build_report.txt').read_text()
fixture=FIXTURE.read_text();match=re.search(r'Checks: (\d+); failures: (\d+)',fixture)
assert match and int(match[2])==0 and 'EXCEPTION ' not in fixture

readme=(PREVIOUS/'Wardale 5AT/README.txt').read_text()
readme=readme.replace('WARDALE 5AT 0.9.6 - EXPERIMENTAL','WARDALE 5AT 0.9.7 - EXPERIMENTAL')
readme=readme.replace('installing 0.9.6.','installing 0.9.7.')
readme=readme.replace('0.9.6 VALIDATION AND FEEDBACK','0.9.7 VALIDATION AND FEEDBACK')
readme=readme.replace('Do not describe 0.9.6 as fully resolving','Do not describe 0.9.7 as fully resolving')
recent='''0.9.7 ACCESS CORRECTIONS
All eight hinged doors now have separate moving player collision: the two
side cab doors, rear cab door, electrical cabinet and four tender service
doors. Closed cab entry doors block walking and remain grabbable; opened
panels move their collision out of the aperture.

A stock-style fall-safety trigger is fitted to the cab floor. This protects
VR room-scale movement; it is not a solid invisible platform. Normal desktop
door protection comes from the actual moving door colliders.

The invisible item-collision envelopes around the running gear no longer
intercept cap-opening grab rays. Walking and item collision remain solid.
Visible model geometry, animation, simulation and cup/save order are unchanged.
The rear cups can be hidden behind the real cab floor in part of the crank
cycle. Stop with the cups exposed, and crouch if needed; their real surrounding
bodywork has deliberately not been made ray-transparent.

The separate Builtin Paints 0.9.6 download is compatible with this update:
its minimum vehicle requirement is 0.9.6, and its artwork is unchanged.
No integrated paint-loader DLL is included.

'''
readme=readme.replace('INSTALL AND UPDATE\n',recent+'INSTALL AND UPDATE\n',1)
readme=readme.replace('ELECTRIC PRIMER INTERLOCKS\n','''RADIO STARTUP
Native steam radio startup prepares boiler pressure, air and lubrication,
but does not open the tender master, oil feed or atomiser, or switch MAIN on.
It is not complete automatic oil-burner setup. Check those controls manually
and use the prime/ignite button as required. A one-time firebox fill cannot
maintain the fire without continuing oil feed. The power/supply interlocks
also apply to the shared ignition request; radio startup does not bypass them.

ELECTRIC PRIMER INTERLOCKS
''',1)
(PACK/'README.txt').write_text(readme,encoding='utf-8')
change='''WARDALE 5AT 0.9.7 - NATIVE ACCESS CORRECTIONS

- Adds separate moving player collision to the seven hinged doors that lacked
  it; retains the existing rear-door collision. Both side cab doors now block
  walking when closed. All eight door apertures clear when fully opened.
- Adds the supported native cab fall-safety trigger and teleport pass-through.
  This is VR room-scale protection, not an invisible solid catcher platform.
- Adds native grab-ray pass-through to exactly the two invisible item-layer
  running-gear guard boxes. Their collision and the walking guards stay solid.
- Preserves all visible meshes, artwork, UVs, animation, simulation, oil-cup
  identities/order and existing 0.9.6 corrections.
- Clarifies native radio startup's manual oil-control requirements.

All six oil cups have accessible service positions. At some crank positions
the rear cups are behind the real cab floor; expose them before oiling.
The existing Builtin Paints 0.9.6 data ZIP works with this version unchanged.
Skin Manager's destruction/reload repaint incompatibility remains unresolved
by this pack. No runtime DLL, dependency or Skin Manager modification added.

This candidate passed isolated geometry/native interaction and preservation
checks. In-game moving-cab, six-cup refill and VR-device acceptance remain.

'''
(PACK/'CHANGELOG.txt').write_text(change+(PREVIOUS/'Wardale 5AT/CHANGELOG.txt').read_text(),encoding='utf-8')
for name in ['UNLICENSE','PERMISSIONS.txt']:shutil.copyfile(PREVIOUS/'Wardale 5AT'/name,PACK/name)
for name in ['FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:
 p=PACK/name
 if p.exists():p.unlink()
info=json.loads((PACK/'Info.json').read_text(encoding='utf-8-sig'));info['HomePage']='https://www.nexusmods.com/derailvalley/mods/1770'
(PACK/'Info.json').write_text(json.dumps(info,indent=2)+'\n')
assert info['Id']=='PROTO5AT' and info['Version']=='0.9.7'
assert info['Requirements']==['DVCustomCarLoader','DVCustomLicenses']
assert 'EntryMethod' not in info and not list(PACK.rglob('*.dll')) and not list(PACK.rglob('skin.json'))

archive=OUT/'Wardale 5AT 0.9.7.zip';files=sorted(p for p in PACK.rglob('*') if p.is_file())
assert not any(p.suffix.lower()=='.zip' for p in files)
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for f in files:z.write(f,f.relative_to(OUT).as_posix())
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for f in files:assert hashlib.sha256(z.read(f.relative_to(OUT).as_posix())).hexdigest()==sha(f)
compat=PREVIOUS/'Wardale 5AT Builtin Paints 0.9.6.zip'
assert sha(compat)=='bc6f88fde1928731f7e1826da718d026b6ff5b13ffaf84439d62c66d0abd7531'
record=dict(version='0.9.7',timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 status='test candidate; no installation/upload; live access acceptance pending',release_ready=False,game_acceptance_pending=True,
 build_checks=1871,build_failures=0,build_warnings=0,preservation_checks=audit['checks'],preservation_failures=0,
 access_fixture=dict(path=str(FIXTURE),checks=int(match[1]),failures=int(match[2]),
   scope='Generated source prefabs, installed native grabber with exact player mask, representative native cup grip shapes; not a complete spawned/imported train or actual oil refill/VR device test.'),
 unchanged_companion=dict(path=str(compat),sha256=sha(compat),minimum_vehicle_version='0.9.6'),
 archive=dict(path=str(archive),bytes=archive.stat().st_size,sha256=sha(archive),bundle_sha256=sha(PACK/'ccl_bundle'),
   files=[dict(path=f.relative_to(PACK).as_posix(),sha256=sha(f)) for f in files]),
 known_limitations=['Skin Manager 4.4.1 explosion/reload overwrite remains external and unresolved here.',
   'Rear cups can be obscured by real cab-floor geometry at some crank positions; stop with cups exposed.'])
(OUT/'release-validation.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record,indent=2))
