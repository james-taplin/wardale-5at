"""Record the standard single-variant correction; retain historical release evidence."""
from pathlib import Path
import hashlib,re,shutil
ROOT=Path(__file__).resolve().parents[1];release='build_out/release025_single_vehicle_entries';OUT=ROOT/release
native=(ROOT/'build_out/cp47_single_vehicle_entries/checks.txt').read_text();assert 'exit code: 0' in native and '\nFAIL ' not in native
bundle=hashlib.sha256((OUT/'Wardale 5AT/ccl_bundle').read_bytes()).hexdigest()
patch=('0.2.5 corrects the packaging mistake that created duplicate paint-specific vehicles. Each parent type now registers one canonical CCL variant: Wardale 5AT (PROTO5AT) and Wardale 5AT Tender (PROTO5AT_tender). The native spawn radio therefore receives two entries, and CCL generates two catalogue pages. Paint selection stays with the existing repaint radio command; separate skin packages and that command are unchanged. No runtime radio DLL or new mod dependency is added.\n\n'
       'The unused duplicate variant registrations PROTO5AT_DVRT and PROTO5AT_tender_DVRT are removed. A read-only scan of the existing JSON saves found saved 5AT vehicles only under the retained canonical IDs; their registry lists included the duplicate IDs, but no saved vehicle used them. Older/imported saves containing actual duplicate-ID vehicles would require the backed-up 0.2.4 pack or a separate migration. Saves were not modified. Both blue and black 4K atlas resources are retained.\n\n'
       'Validation: build 1,359/0; exported catalogue 32/0; retained exterior/livery resources 45/0; old-defect reproduction and actual CCL variant mapping 15/0. The installed G-29 and Dreyfuss bundles also register one variant per vehicle. The discarded, uninstalled radio-helper experiment is archived under reference/cp47_before_livery_grouping and build_out/release025_menu_catalogue; it must not be installed. Next-game spawn radio, catalogue and existing repaint-command acceptance remains pending.\n')
names=['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','HANDOFF.md','PROGRESS.md','docs/5AT_LOCOMOTIVE_REPORT.md','docs/5AT_OPERATING_GUIDE.md','docs/CLAUDE_REVIEW_REQUEST.md']
for name in names:
 p=ROOT/name;t=p.read_text(encoding='utf-8-sig')
 if name in ['FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:
  t=t.replace('Checkpoint 46 — 11 October 2026. Wardale 5AT 0.2.4.','Checkpoint 47 — 11 October 2026. Wardale 5AT 0.2.5.',1)
  t=t.replace('Release: build_out/release024_fire_window_fuel_cut_v3;','Release: '+release+';',1)
  t=t.replace('Native blue radio names: Wardale 5AT / Wardale 5AT Tender; black names add (DVRT).','Spawn radio and catalogue contain only Wardale 5AT / Wardale 5AT Tender. Paint selection uses the existing repaint radio command.',1)
  t=t.replace('outside the CCL-only pack','outside the CCL-only pack')
 if name=='README.txt':
  t=t.replace('Wardale 5AT 0.2.4 — checkpoint 46 (11 October 2026)','Wardale 5AT 0.2.5 — checkpoint 47 (11 October 2026)',1)
  start=t.index('NATIVE BASE FINISHES');end=t.index('\nBRAKES',start)
  t=t[:start]+('SPAWN AND PAINT\nSpawn radio and vehicle catalogue list just Wardale 5AT and Wardale 5AT Tender.\nEach is one CCL variant using its original saved vehicle ID. Choose the exterior\nfinish through the existing repaint radio command. The blue base maps and black\nDVRT atlas resources remain 4K. Separate skin packages are untouched; their\nother session owns their deployment. No extra radio DLL is required.\n')+t[end:]
  t=t.replace('Release: build_out/release024_fire_window_fuel_cut_v3/Wardale 5AT.','Release: '+release+'/Wardale 5AT.',1)
  t=t.replace('the 0.2.3 backup.','the 0.2.4 backup.',1).replace('tools/InstallFireFuel024.ps1','tools/InstallSingleVehicle025.ps1',1)
 if name=='HANDOFF.md':
  first=t.index('Updated ');last=t.index('\n\n',first)
  t=t[:first]+('Updated 11 October 2026. Checkpoint 47: **Wardale 5AT 0.2.5**; verify its installation receipt. Standard CCL setup: one original engine variant and one original tender variant, producing just Wardale 5AT / Wardale 5AT Tender in spawn radio and catalogue. Existing repaint route is unchanged. No radio DLL ships. Latest release: `'+release+'`; sealed 0.2.4 is the rollback baseline. Sealed fire window remains below unchanged arm-height firing controls; the FUEL CUT correction still needs in-game acceptance. Separate helpers, skins and saves are untouched.')+t[last:]
  t=t.replace('- Release: `build_out/release024_fire_window_fuel_cut_v3/Wardale 5AT`; bundle SHA256 `de35fec6d9b4d89fd23f6aaf45a31b264b2acd88cfb715200d9254fec21fecb6`.','- Release: `'+release+'/Wardale 5AT`; bundle SHA256 `'+bundle+'`.')
  t=t.replace('Current export/source comparison: `tools/audit_release024.py`;','Current export/source comparison: `tools/audit_release025.py`; previous patch audit: `tools/audit_release024.py`;')
  t=t.replace('Current deployment: `tools/InstallFireFuel024.ps1`, guarded to sealed 0.2.4 and verified installed 0.2.3 with backup/rollback.','Current deployment: `tools/InstallSingleVehicle025.ps1`, guarded to sealed 0.2.5 and verified installed 0.2.4 with backup/rollback. `InstallFireFuel024.ps1` is historical.')
 if name.startswith('docs/'):
  t=t.replace('Model 0.2.4','Model 0.2.5',1).replace('model 0.2.4','model 0.2.5',1)
  t=t.replace('Latest release: build_out/release024_fire_window_fuel_cut_v3;','Latest release: '+release+';',1)
  t=t.replace('main pack uses CCL 3.1.9 without a runtime patch DLL. Blue Wardale 5AT and black DVRT finishes are native CCL base variants using the current 4K artwork.','main pack uses CCL 3.1.9 without a runtime patch DLL. It registers one engine and one tender variant; the existing repaint command selects the finish. Current 4K artwork is retained.')
  t=t.replace('Choose Wardale 5AT for the richer blue design finish or Wardale 5AT (DVRT) for the heavily weathered black finish through CCL\'s native vehicle/livery selection. Each engine variant selects its matching tender in the trainset. These base finishes do not require Skin Manager; separate source skin packs are untouched and their other session manages deployment. Existing saved blue IDs are preserved. A manually selected Skin Manager skin can override the base artwork until reset; native CCL variants do not add new paint-can themes.','Spawn Wardale 5AT and Wardale 5AT Tender; those are the only two 5AT vehicle entries. Use the existing repaint radio command to select the exterior finish. Separate skin packages and that command are unchanged. The original vehicle IDs and engine/tender trainset remain. The black finish is no longer a separately spawnable vehicle.')
  if name.endswith('CLAUDE_REVIEW_REQUEST.md'):
   t=t.replace('Please independently review Wardale 5AT 0.2.4','Please independently review Wardale 5AT 0.2.5',1)
   t=t.replace('particularly the restored sealed fire window and still-unconfirmed FUEL CUT correction','particularly the standard single-variant radio/catalogue correction and retained fire-window/FUEL CUT changes',1)
   t=t.replace('Latest bundle: `build_out/release024_fire_window_fuel_cut_v3/Wardale 5AT/ccl_bundle`. SHA256: `de35fec6d9b4d89fd23f6aaf45a31b264b2acd88cfb715200d9254fec21fecb6`.','Latest bundle: `'+release+'/Wardale 5AT/ccl_bundle`. SHA256: `'+bundle+'`.')
 if '\n## Patch 0.2.5\n' not in t:t+='\n## Patch 0.2.5\n\n'+patch
 p.write_text(t,encoding='utf-8')
for name in ['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:shutil.copy2(ROOT/name,OUT/'Wardale 5AT'/name)
print('Updated current source docs, guide, handover and review request; staged the four pack docs.')
