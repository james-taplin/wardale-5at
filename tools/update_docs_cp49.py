"""Record the four requested geometry corrections without claiming game deployment."""
from pathlib import Path
import hashlib,shutil
ROOT=Path(__file__).resolve().parents[1];release='build_out/release027_cab_joints';OUT=ROOT/release
bundle=hashlib.sha256((OUT/'Wardale 5AT/ccl_bundle').read_bytes()).hexdigest()
patch=('0.2.7 is staged, not installed; the running game retains verified 0.2.6. This is a focused geometry correction. '
       'Measured 0.2.6 defects: frame seating edge 20 mm below the cab-floor underside, backhead bottom 50 mm above the floor, '
       'lower plate half-width 580 mm versus the wheelwell lining at 625 mm, and viewport rear flange 91 mm clear of the backhead.\n\n'
       'The rear frame seating edge now extends to Y=1.365, 5 mm into the unchanged floor underside. '
       'The backhead bottom now reaches Y=1.395, 5 mm into the floor, and the lower plate half-width is 635 mm, overlapping the lining. '
       'These derived-mesh changes apply to all three LODs. Only the two ignition-plaque triangles are removed; its unused atlas cell stays intact. '
       'The sealed fire window stays central at Y=1.94 and moves back to Z=-2.733: its flange overlaps the plate by 6 mm and its flame surface remains 3 mm clear. '
       'Physical ignition/oil-feed/atomiser controls retain their arm-height positions. All UVs, texture artwork, animation, simulation, licence/prices and city spawn configuration are retained.\n\n'
       'Evidence: unchanged 0.2.6 defect reproduction 29/0; corrected joint measurements/LOD renders and existing collision, access and UV checks in '
       'renders/cp49_cab_joints_acceptance/checks.txt. Build 1,359/0, catalogue 32/0, exterior resources 45/0 and exported career data 16/0. '
       'The first baseline fixture incorrectly measured the outer boiler instead of the plate and assumed the artwork had three LODs; its failed diagnostics are archived, '
       'and the corrected baseline measures the actual plate and single always-visible artwork mesh. See tools/audit_release027.py for exported geometry/UV and protected-data comparisons. '
       'No new runtime DLL, textures or settings changes. The independent skin session owns its package. Next-game inspection of these joints remains required.\n')
names=['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','HANDOFF.md','PROGRESS.md','docs/5AT_LOCOMOTIVE_REPORT.md','docs/5AT_OPERATING_GUIDE.md','docs/CLAUDE_REVIEW_REQUEST.md']
for name in names:
 p=ROOT/name;t=p.read_text(encoding='utf-8-sig')
 if name=='README.txt':
  t=t.replace('Wardale 5AT 0.2.6 — checkpoint 48; installed 12 October 2026','Wardale 5AT 0.2.7 — checkpoint 49 (12 October 2026), STAGED',1)
  start=t.index('INSTALLATION / SOURCE');end=t.index('Source texture provenance:',start)
  t=t[:start]+('INSTALLATION / SOURCE\nCandidate: '+release+'/Wardale 5AT.\nInstalled game pack remains 0.2.6; close the game before replacing it.\nPrepared installer: tools/InstallCabJoints027.ps1, sealed manifest and verified\nten-file 0.2.6 backup/rollback. Build.ps1 builds only.\n')+t[end:]
 elif name in ['FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','PROGRESS.md']:
  t=t.replace('Checkpoint 48 — 12 October 2026. Wardale 5AT 0.2.6 installed.','Checkpoint 49 — 12 October 2026. Wardale 5AT 0.2.7 staged; installed 0.2.6 remains.',1)
  t=t.replace('Candidate: build_out/release026_career_integration_final; see release-validation.json and release_manifest.json. Installed hashes/rollback are recorded in installation_receipt.json.', 'Candidate: '+release+'; see release-validation.json and release_manifest.json. No 0.2.7 installation receipt yet.',1)
 if name=='HANDOFF.md':
  start=t.index('Updated ');end=t.index('\n\n',start)
  t=t[:start]+('Updated 12 October 2026. Checkpoint 49: **Wardale 5AT 0.2.7 staged, not installed**. Game running; installed 0.2.6 is untouched. '
   'Cab frame/floor and backhead floor/lower-side gaps are closed at all LODs. Ignition plaque removed; sealed window flange seated into the backhead below unchanged arm-height controls. '
   'UVs, texture files, animation, simulation, career data and two vehicle entries are retained. Candidate `'+release+'`; bundle SHA256 `'+bundle+'`. '
   'Read its release-validation.json and cabJoints-checks.txt. Next-game inspection required; separate skin work is not part of this patch.')+t[end:]
  t=t.replace('Current export/source comparison: `tools/audit_release026.py`;', 'Current export/source comparison: `tools/audit_release027.py`; career audit: `tools/audit_release026.py`;',1)
  t=t.replace('Verified deployment: `tools/InstallCareer026.ps1`','Prepared geometry deployment: `tools/InstallCabJoints027.ps1`, guarded to installed 0.2.6 with a ten-file backup/rollback. Previous verified deployment: `tools/InstallCareer026.ps1`',1)
 elif name.endswith('5AT_LOCOMOTIVE_REPORT.md'):
  t=t.replace('Model 0.2.6 installed on 12 October 2026;', 'Model 0.2.7 staged; installed 0.2.6;',1)
  t=t.replace('Latest candidate: build_out/release026_career_integration_final; verified deployment and 0.2.5 rollback are recorded in installation_receipt.json.', 'Latest candidate: '+release+'; not installed. The 0.2.6 deployment receipt remains in release026_career_integration_final.',1)
 elif name.endswith('5AT_OPERATING_GUIDE.md'):
  t=t.replace('Model 0.2.6 installed on 12 October 2026,','Model 0.2.7 staged (installed model remains 0.2.6),',1)
 elif name.endswith('CLAUDE_REVIEW_REQUEST.md'):
  t=t.replace('installed Wardale 5AT 0.2.6 career integration','staged Wardale 5AT 0.2.7 cab geometry correction and retained career integration',1)
  t=t.replace('Candidate: build_out/release026_career_integration_final/Wardale 5AT/ccl_bundle.','Candidate: '+release+'/Wardale 5AT/ccl_bundle.',1)
  start=t.index('Bundle SHA256: ');end=t.index('\n',start);t=t[:start]+'Bundle SHA256: '+bundle+'.'+t[end:]
  t=t.replace('installation requires a closed game and the verified 0.2.5 baseline.', '0.2.7 installation requires a closed game and the verified 0.2.6 baseline.',1)
 if '\n## Patch 0.2.7\n' not in t:t+='\n## Patch 0.2.7\n\n'+patch
 p.write_text(t,encoding='utf-8')
for name in names[:4]:shutil.copy2(ROOT/name,OUT/'Wardale 5AT'/name)
print('Current docs/handover/guide/review request updated for staged 0.2.7; installed 0.2.6 untouched.')
