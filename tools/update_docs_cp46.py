"""Update current source documentation for checkpoint 46; never modify older releases."""
from pathlib import Path
import hashlib,re,shutil
ROOT=Path(__file__).resolve().parents[1]
release='build_out/release024_fire_window_fuel_cut_v3'
out=ROOT/release
bundle=hashlib.sha256((out/'Wardale 5AT/ccl_bundle').read_bytes()).hexdigest()
native=(ROOT/'renders/cp46_fire_fuel_patch_final_v2/checks.txt').read_text()
assert 'exit code: 0' in native and '\nFAIL ' not in native
count=re.search(r'Checks: (\d+); exit code: 0',native)[1]
regression=(ROOT/'build_out/cp46_fuel_regression/checks.txt').read_text()
assert 'exit code: 0' in regression and '\nFAIL ' not in regression
regression_count=re.search(r'Checks: (\d+); exit code: 0',regression)[1]
patch=("0.2.4 restores the sealed animated fire window, centrally below the firing controls. "
       "Every physical control remains in its 0.2.3 position, including the arm-height oil-feed, atomiser and ignition controls. "
       "The obsolete lower opening/hatch stays removed. The flame responds to fire-on state, temperature, combustion and oxygen, with shader animation.\n\n"
       "FUEL CUT now uses a native IndicatorModelChanger with a static emissive lit lens. Its native port reader reads 1 minus tender master and gates on MAIN directly. "
       "The existing MAIN-powered 0.5 W battery load is retained. With MAIN on, closing/disconnecting the tender fuel supply should illuminate the lamp; opening the supply or switching MAIN off extinguishes it. "
       "James confirmed that closing the tender switch stopped metered flow, so the supply signal reached the engine. The original dark-lamp symptom was not reproduced in isolated native/render tests; no specific root cause is claimed. Next-game acceptance is required.\n\n"
       f"Evidence: 1,359 build checks, 32 exported catalogue checks, 71 native livery checks, {count} fire/fuel native checks and {regression_count} existing cab/fuel regression checks pass. "
       "The fire/fuel bench uses synchronized authoring prefabs through the installed CCL AutoMapper and native broadcast/fuse/indicator classes; player-bundle serialized wiring is audited independently with UnityPy. "
       "Loading simulation proxies from the player bundle in the old authoring Editor yielded empty fields in the extended fixture; those failing experiments remain archived and are not game-failure evidence. "
       "Both paints were rendered in low light, including flame animation and full-backhead placement. Existing texture data, meshes, animations, physical-control transforms and native simulation parameters are preserved; only the sealed window meshes/read-only signal nodes and warning presentation are added. "
       "Brake/truck helper packages, separate skin packages and saves are untouched.\n")
def read(name):return (ROOT/name).read_text(encoding='utf-8-sig')
def write(name,text):(ROOT/name).write_text(text,encoding='utf-8')
for name in ['FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:
 t=read(name)
 t=t.replace('Checkpoint 45 — 10 October 2026. Wardale 5AT 0.2.3.','Checkpoint 46 — 11 October 2026. Wardale 5AT 0.2.4.',1)
 t=t.replace('Release: build_out/release023_nose_labels_names;','Release: '+release+';',1)
 t=t.replace('Wardale Brakes 0.1.1 and the separate truck interpolation installation are unchanged.','Wardale Brakes 0.1.1 and the separate truck helper packages are untouched by this patch.')
 if name=='FEATURES.md':t=t.replace('Old firedoor/view hatch removed; firing/ignition controls centred.','Old lower firedoor/view hatch removed; sealed live fire window below unchanged arm-height firing/ignition controls.')
 if '\n## Patch 0.2.4\n' not in t:t+='\n## Patch 0.2.4\n\n'+patch
 write(name,t)
t=read('README.txt')
t=t.replace('Wardale 5AT 0.2.3 — checkpoint 45 (10 October 2026)','Wardale 5AT 0.2.4 — checkpoint 46 (11 October 2026)',1)
t=t.replace('Release: build_out/release023_nose_labels_names/Wardale 5AT.','Release: '+release+'/Wardale 5AT.')
t=t.replace('the 0.2.2 backup.','the 0.2.3 backup.')
t=t.replace('tools/InstallVisualPatch023.ps1','tools/InstallFireFuel024.ps1')
t=t.replace('PATCH 0.2.3 EVIDENCE','PREVIOUS PATCH 0.2.3 EVIDENCE')
t=t.replace('shadow is plausible. Outdoor confirmation is pending; no nose mesh change claimed.','shadow is plausible. James confirmed the line disappeared in different light; no nose mesh change was needed.')
if '\nPATCH 0.2.4\n' not in t:t+='\nPATCH 0.2.4\n'+patch
write('README.txt',t)
t=read('HANDOFF.md')
first=t.index('Updated ');last=t.index('\n\n',first)
t=t[:first]+("Updated 11 October 2026. Checkpoint 46: **Wardale 5AT 0.2.4**; verify installation_receipt.json for installation state. "
            "Sealed fire window restored centrally below unchanged arm-height controls. FUEL CUT display uses native model switching and native reader MAIN gating. "
            "The original dark-lamp symptom still needs in-game acceptance; it was not reproduced in native benches. "
            "Separate helper and skin packages are preserved. Latest release: `"+release+"`; sealed 0.2.3 is the preceding baseline.")+t[last:]
t=t.replace('- Release: `build_out/release023_nose_labels_names/Wardale 5AT`; bundle SHA256 `1709773e6e4ff1369da39c2ee6de9fd99b23412789ae93b4c2d659ce3e21ad36`.','- Release: `'+release+'/Wardale 5AT`; bundle SHA256 `'+bundle+'`.')
t=t.replace('0.2.3 visual radio/front/back/occlusion/font checks 26/0','Previous 0.2.3 visual radio/front/back/occlusion/font checks 26/0',1)
t=t.replace('Current build gates 1,329/0;','That release\'s build gates 1,329/0;',1)
t=t.replace('Earlier 0.2.1 HUD/gameplay 71/0, cab/fuel 87/0 and linkage/seats/enclosure 6/0 remain applicable to the unchanged geometry/controls.','Earlier 0.2.1 HUD/gameplay 71/0 and linkage/seats/enclosure 6/0 remain relevant to unchanged geometry/controls. Cab/fuel checks were rerun at checkpoint 46: 87/0.',1)
t=t.replace('## Optional global truck smoothing\n','## Optional global truck smoothing\n\nHistorical implementation below. At checkpoint 46, the installed `DVLocoBogieInterpolation` directory is absent and `DVLocoBogieVisuals` is present. The separate truck session owns that replacement; this patch does not change it or claim validation of its latest build.\n',1)
t=t.replace('Current export/source comparison: `tools/audit_release023.py`;','Current export/source comparison: `tools/audit_release024.py`; historical label visual checks: `tools/audit_release023.py`;')
t=t.replace('Current deployment: `tools/InstallVisualPatch023.ps1`, guarded to sealed 0.2.3 and verified installed 0.2.2 with backup/rollback.','Current deployment: `tools/InstallFireFuel024.ps1`, guarded to sealed 0.2.4 and verified installed 0.2.3 with backup/rollback. `InstallVisualPatch023.ps1` is historical.')
t=t.replace('- Previous pack: `build_out/release022_base_liveries_final` (sealed 0.2.2); 0.2.3 records its verified nine-file backup.','- Previous pack: `build_out/release023_nose_labels_names` (sealed 0.2.3); 0.2.4 records its verified nine-file backup. Earlier pack: `build_out/release022_base_liveries_final` (sealed 0.2.2); 0.2.3 records that backup.')
if '\n## Checkpoint 46 — fire-window and fuel warning\n' not in t:t+='\n## Checkpoint 46 — fire-window and fuel warning\n\n'+patch+"\nCurrent build/check/deployment: unity_src/Build.ps1, unity_src/CheckFireFuelPatch.ps1, tools/audit_release024.py, tools/InstallFireFuel024.ps1. "
write('HANDOFF.md',t)
for name in ['docs/5AT_LOCOMOTIVE_REPORT.md','docs/5AT_OPERATING_GUIDE.md','docs/CLAUDE_REVIEW_REQUEST.md']:
 t=read(name)
 t=t.replace('Model 0.2.3','Model 0.2.4',1).replace('model 0.2.3','model 0.2.4',1)
 if name.endswith('5AT_LOCOMOTIVE_REPORT.md'):
  t=t.replace('10 October 2026. Model 0.2.4','11 October 2026. Model 0.2.4',1)
  t=t.replace('Latest release: build_out/release023_nose_labels_names;','Latest release: '+release+';',1)
  t=t.replace('There is no coal firedoor or observation hatch. The obsolete assemblies have been removed and the firing controls placed centrally on the backhead.','There is no coal firedoor or opening observation hatch. The broken lower assemblies remain removed. A sealed animated viewing window sits centrally below the unchanged arm-height firing controls.')
  t=t.replace('Current 0.2.3 adds the 26 visual and 85 export/source checks described below.','Previous 0.2.3 added the 26 visual and 85 export/source checks described below. Current 0.2.4 evidence is recorded in its patch section.')
 if name.endswith('5AT_OPERATING_GUIDE.md'):
  t=t.replace('FUEL CUT is a shutoff/disconnection warning with MAIN on.','The sealed fire window beneath the arm-height firing controls shows a live, animated indication of combustion. It has no opening hatch. FUEL CUT is a shutoff/disconnection warning with MAIN on.')
 if name.endswith('CLAUDE_REVIEW_REQUEST.md'):
  t=t.replace('Please independently review Wardale 5AT 0.2.3','Please independently review Wardale 5AT 0.2.4',1)
  t=t.replace('particularly the ancillary text depth/culling and vehicle naming correction','particularly the restored sealed fire window and still-unconfirmed FUEL CUT correction',1)
  t=t.replace('Latest bundle: `build_out/release023_nose_labels_names/Wardale 5AT/ccl_bundle`. SHA256: `1709773e6e4ff1369da39c2ee6de9fd99b23412789ae93b4c2d659ce3e21ad36`.','Latest bundle: `'+release+'/Wardale 5AT/ccl_bundle`. SHA256: `'+bundle+'`.')
  t=t.replace('Current 0.2.3 checks:','Previous 0.2.3 checks:')
 if '\n## Patch 0.2.4\n' not in t:t+='\n## Patch 0.2.4\n\n'+patch
 write(name,t)
t=read('PROGRESS.md')
if '\n## Checkpoint 46 — 11 October 2026\n' not in t:t+='\n## Checkpoint 46 — 11 October 2026\n\n'+patch+f'\nRelease: {release}. Bundle SHA256: {bundle}. Installation status: see installation_receipt.json.\n'
write('PROGRESS.md',t)
for name in ['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:shutil.copy2(ROOT/name,out/'Wardale 5AT'/name)
print('Current source docs, handover, guide and review request updated; four pack docs staged.')
