"""Package the single-download 0.9.7 test candidate; no installation/upload."""
from pathlib import Path
import datetime,hashlib,json,re,shutil,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release097_integrated';PACK=OUT/'Wardale 5AT'
PREVIOUS=ROOT/'build_out/release096_access_safety/Wardale 5AT'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
audit=json.loads((OUT/'checks/preservation.json').read_text());assert audit['failures']==0 and audit['candidate_sha256']==sha(PACK/'ccl_bundle')
assert 'TOTAL 1875 checks; 0 failures' in (OUT/'validation.txt').read_text()
assert 'warnings: 0' in (OUT/'build_report.txt').read_text()
loader=ROOT/'reference/cp70_release097/integrated_loader_final/integrated-paints.txt'
loader_counts=re.search(r'Checks: (\d+); failures: (\d+)',loader.read_text());assert loader_counts and int(loader_counts[1])>=81 and int(loader_counts[2])==0
motion=ROOT/'reference/cp70_release097/motion097_player_body/moving-cab.txt'
assert 'Checks: 398; failures: 0' in motion.read_text()
panels=ROOT/'reference/cp70_release097/integrated_actual_panels_final/checks.txt'
assert 'Checks: 51; failures: 0' in panels.read_text()
access=ROOT/'reference/cp70_release097/access097/checks.txt'
assert 'Checks: 89; failures: 0' in access.read_text()

readme=(PREVIOUS/'README.txt').read_text()
readme=readme.replace('WARDALE 5AT 0.9.6 - EXPERIMENTAL','WARDALE 5AT 0.9.7 - EXPERIMENTAL')
readme=readme.replace('0.9.6 ACCESS CORRECTIONS','RETAINED ACCESS CORRECTIONS')
readme=readme.replace('RETAINED ACCESS CORRECTIONS\n','''CAB CLEARANCE CORRECTION
The running-gear collision guards formerly rose 360 mm above the cab deck.
Their rear sections now stop below the floor, leaving the crew standing areas
clear. Front running-gear protection and the actual wheelwell surfaces remain.
This corrects a measured invisible obstruction; the separate report of clipping
at 40+ km/h is still under investigation.

RETAINED ACCESS CORRECTIONS
''')
readme=readme.replace('installing 0.9.6.','installing 0.9.7.')
start=readme.index('When updating 0.9.4/0.9.5,');end=readme.index('IF YOU USE SKIN MANAGER\n',start)
readme=readme[:start]+'''Close the game before updating. Remove the previous main 5AT mod through
UMM, then install the 0.9.7 main ZIP. Remove the old separate Builtin Paints
compatibility mod as well; it is now redundant. Keep saves and separate brake
or 4K skin mods. Restart the game after installation.

Keep the BuiltinPaints folder INSIDE the new 0.9.7 main mod: those included
files supply the paints. It is only the older separate companion mod that
you should remove.

'''+readme[end:]
readme=readme.replace('0.9.6 VALIDATION AND FEEDBACK','0.9.7 VALIDATION AND FEEDBACK')
readme=readme.replace('The separate Builtin Paints 0.9.6 download is compatible with this update:\nits minimum vehicle requirement is 0.9.6, and its artwork is unchanged.\nNo integrated paint-loader DLL is included.\n\n','')
begin=readme.index('IF YOU USE SKIN MANAGER\n');end=readme.index('FINDING THE LOCOMOTIVE\n',begin)
readme=readme[:begin]+'''PAINTS ARE INCLUDED IN THIS MAIN DOWNLOAD
The existing 2K DVRT, DVRT New and sandblasted maps and definitions are now
inside this mod. Skin Manager remains optional. A small included DLL registers
only these paints after CCL finishes registering the locomotive and tender.
It uses no Harmony patches and introduces no new required mod.

Remove the separate PROTO5AT_BuiltinPaints 0.9.6 companion when updating;
you no longer need it. If it is still active at startup, the helper leaves
paint ownership to it to avoid duplicate registration. Optional external 4K
packs remain separate. Restart after changing these installations.

'''+readme[end:]
readme=readme.replace('Do not describe 0.9.6 as fully resolving','Do not describe 0.9.7 as fully resolving')
readme=readme.replace('this CCL-only candidate. The 2K companion fixes doors/hatches; it does not fix\nthat explosion/reload interaction.',
 'this candidate. The included 2K paints fix doors/hatches; they do not fix\nthat explosion/reload interaction.')
notice='''REPORTED CAB/TENDER CLIPPING AT SPEED
A 0.9.6 report describes clipping at 40+ km/h in the driver/fireman positions.
Controlled floor, native carry and motion checks have not reproduced it.
This release does not claim that report fixed. Actual desktop/VR movement,
leaning, slopes, frame stalls, gangway transitions and mod interactions still
need a matching gameplay capture. Please include desktop/VR mode, route,
direction, player action and a clip/log if you encounter it.

'''
readme=readme.replace('0.9.7 VALIDATION AND FEEDBACK\n',notice+'0.9.7 VALIDATION AND FEEDBACK\n')
(PACK/'README.txt').write_text(readme,encoding='utf-8')
(PACK/'CHANGELOG.txt').write_text('''WARDALE 5AT 0.9.7 - ONE DOWNLOAD FOR MODEL AND BUILT-IN PAINTS

- Includes all six existing 2K paint definitions and eighteen unchanged PNGs
  in the main mod, with one small optional Skin Manager registration DLL.
- Defers only this pack's registration until after CCL activation. It removes
  its update callback immediately after the bounded job; no Harmony patches.
- Skin Manager remains optional, with the same main-mod dependencies.
- Retains existing vehicle IDs, paint names, cab art, 4K compatibility, visible
  model, animation, controls and simulation.
- Splits the broad running-gear collision guards at the front of the cab,
  removing their invisible 360 mm intrusion above the crew's deck. The rear
  sections stay below the floor; real wheelwell collision and cap access remain.
- The old separate Builtin Paints companion is no longer needed. If still
  active at startup it remains the paint owner; remove it on a clean update.

INVESTIGATION STATUS
The reported 40+ km/h cab/tender clipping is not yet reproduced or fixed.
Controlled native carry/motion tests pass but do not replace a matching game
run. No speculative collision enlargement or player-parenting patch added.
Skin Manager's separate destroyed-prefab theme overwrite is not fixed here.
Full-game clean startup, repainting, saves and streaming still need acceptance.

'''+(PREVIOUS/'CHANGELOG.txt').read_text(),encoding='utf-8')
for name in ['UNLICENSE','PERMISSIONS.txt']:shutil.copyfile(PREVIOUS/name,PACK/name)
for name in ['FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:
 p=PACK/name
 if p.exists():p.unlink()
files=sorted(p for p in PACK.rglob('*') if p.is_file());assert len(files)==35
assert len(list(PACK.rglob('Info.json')))==1 and len(list(PACK.rglob('*.dll')))==1
assert not any(p.suffix.lower()=='.zip' for p in files)
archive=OUT/'Wardale 5AT 0.9.7.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for f in files:z.write(f,f.relative_to(OUT).as_posix())
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None and {n.split('/')[0] for n in z.namelist()}=={'Wardale 5AT'}
 for f in files:assert hashlib.sha256(z.read(f.relative_to(OUT).as_posix())).hexdigest()==sha(f)
record=dict(version='0.9.7',timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='test candidate, not installed/uploaded; clipping report unresolved',release_ready=False,game_acceptance_pending=True,
 build_checks=1875,build_failures=0,build_report_warnings=0,preservation_checks=audit['checks'],preservation_failures=0,
 loader_fixture=dict(path=str(loader),checks=int(loader_counts[1]),failures=0,scope='actual UMM DLL load/activation and native SM discovery/repaint; CCL import body controlled, representative panels'),
 motion_fixture=dict(path=str(motion),checks=398,failures=0,scope='exact bundle; native idle locomotion, carry and interior sync; controller dimensions native; controlled frame stepping, not complete FPC/VR/LOD gameplay'),
 actual_model_panel_fixture=dict(path=str(panels),checks=51,failures=0,scope='bundled DLL and actual embedded 2K maps, authored engine/tender panel/LOD slots and retained cab atlas, isolated Play Mode'),
 access_fixture=dict(path=str(access),checks=89,failures=0,scope='door collision/grabbing and native oil-cap ray regression; actual oil-can refill still needs gameplay'),
 archive=dict(path=str(archive),sha256=sha(archive),bundle_sha256=sha(PACK/'ccl_bundle'),bytes=archive.stat().st_size,files=[dict(path=f.relative_to(PACK).as_posix(),sha256=sha(f)) for f in files]),
 limitations=['40+ km/h clipping report is not reproduced or fixed.','SM destroyed-prefab repaint remains external; Dads Toolbox is optional and not bundled.','Full-game clean boot, repainting, streaming and saves not performed.'])
(OUT/'release-validation.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:record[k] for k in ['version','status','preservation_checks','archive']},indent=2))
