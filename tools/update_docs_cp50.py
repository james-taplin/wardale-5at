"""Keep current release guidance and the handover aligned with the rear-door fix."""
from pathlib import Path
import json,hashlib,shutil,sys
ROOT=Path(__file__).resolve().parents[1];release='build_out/release028_rear_door';OUT=ROOT/release
installed='--installed' in sys.argv
state='installed' if installed else 'staged'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
bundle=sha(OUT/'Wardale 5AT/ccl_bundle')
names=['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','HANDOFF.md','PROGRESS.md','docs/5AT_LOCOMOTIVE_REPORT.md','docs/5AT_OPERATING_GUIDE.md','docs/CLAUDE_REVIEW_REQUEST.md']
patch=('0.2.8 '+state+' on 12 October 2026. The rear gangway door now carries an enabled, non-trigger BoxCollider using '
 'CCL InteriorNonStandardLayerProxy (Train_Walkable). The former grab collider was on Interactable, which did not block walking. '
 'The new collider follows the existing 0..100 degree hinge and remains separate from the grab collider. '
 'This is the same supported native arrangement checked in installed BR86 and Class DCB; no runtime DLL is added. '
 'James reports the 0.2.7 geometry looks great; retain its sealed cab/backhead joints, seated animated viewport and removed ignition plaque. '
 'All existing meshes/UVs, textures, control positions, animation, simulations, career prices/spawns, vehicle IDs and separate skins remain unchanged. '
 'Evidence: renders/cp50_rear_door_baseline reproduces the closed-door collision defect; renders/cp50_rear_door_final checks walking-capsule blocking from both sides, '
 'partial opening, clearance fully open and blocking after reclosing. These are editor physics queries using the installed importer layer rules; '
 'live-game walkthrough, grabbing and reopening still require next-drive confirmation. '
 'Release and protected-data audit: '+release+'/release-validation.json; installer tools/InstallRearDoor028.ps1.\n')
for name in names:
 p=ROOT/name;t=p.read_text(encoding='utf-8-sig')
 if name=='README.txt':
  lines=t.splitlines();lines[0]='Wardale 5AT 0.2.8 — checkpoint 50; '+state+' 12 October 2026';t='\n'.join(lines)+'\n'
  a=t.index('INSTALLATION / SOURCE');b=t.index('Source texture provenance:',a)
  t=t[:a]+('INSTALLATION / SOURCE\nCurrent release: '+release+'/Wardale 5AT.\nState: '+state+'. Receipt and verified rollback are recorded on installation.\nInstaller: tools/InstallRearDoor028.ps1; guarded to installed 0.2.7.\nBuild.ps1 builds only.\n')+t[b:]
 elif name in ('FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','PROGRESS.md'):
  lines=t.splitlines();lines[0]='Checkpoint 50 — 12 October 2026. Wardale 5AT 0.2.8 '+state+'.';t='\n'.join(lines)+'\n'
  t=t.replace('Candidate: build_out/release027_cab_joints;', 'Current release: '+release+';',1)
 elif name.endswith('5AT_LOCOMOTIVE_REPORT.md') or name.endswith('5AT_OPERATING_GUIDE.md'):
  t=t.replace('Model 0.2.7 installed on 12 October 2026','Model 0.2.8 '+state+' on 12 October 2026',1)
  t=t.replace('Model 0.2.8 staged on 12 October 2026','Model 0.2.8 '+state+' on 12 October 2026',1)
  t=t.replace('Latest candidate: build_out/release027_cab_joints','Latest release: '+release,1)
 elif name=='HANDOFF.md':
  a=t.index('Updated ');b=t.index('\n\n',a)
  t=t[:a]+('Updated 12 October 2026. Checkpoint 50: **Wardale 5AT 0.2.8 '+state+'**. Rear-door player collider added using the native CCL layer proxy; '
   'closed and reclosed door block walking, fully open door clears the gangway in editor sweeps. User accepted 0.2.7 cab geometry visually. '
   'Release `'+release+'`; bundle SHA256 `'+bundle+'`. Native pack only; all existing art, mesh, simulation, career and repaint configuration preserved. '
   'Live rear-door operation requires next-drive confirmation.')+t[b:]
  a=t.index('\n- ',t.index('## Current release and fixes'))+1;b=t.index('\n',a)
  t=t[:a]+'- Current '+state+' release: `'+release+'/Wardale 5AT`; deployment receipt: `'+release+'/installation_receipt.json` (created on installation). Previous 0.2.7 receipt: `build_out/release027_cab_joints/installation_receipt.json`.'+t[b:]
  t=t.replace('Current export/source comparison: `tools/audit_release027.py`','Current export/source comparison: `tools/audit_release028.py`',1)
  t=t.replace('Prepared geometry deployment: `tools/InstallCabJoints027.ps1`, guarded to installed 0.2.6 with a ten-file backup/rollback.','Rear-door deployment: `tools/InstallRearDoor028.ps1`, guarded to installed 0.2.7 with a ten-file backup/rollback.',1)
  t=t.replace('Verified geometry deployment: `tools/InstallCabJoints027.ps1`, guarded to installed 0.2.6 with a ten-file backup/rollback.','Verified rear-door deployment: `tools/InstallRearDoor028.ps1`, guarded to installed 0.2.7 with a ten-file backup/rollback.',1)
 elif name.endswith('CLAUDE_REVIEW_REQUEST.md'):
  t=t.replace('installed Wardale 5AT 0.2.7','Wardale 5AT 0.2.8 '+state,1)
  t=t.replace('Wardale 5AT 0.2.8 staged cab geometry correction','Wardale 5AT 0.2.8 '+state+' rear-door collision correction',1)
  t=t.replace('Mods/PROTO 5AT (0.2.7)','Mods/PROTO 5AT (0.2.8)',1) if installed else t
  t=t.replace('build_out/release027_cab_joints/Wardale 5AT/ccl_bundle',release+'/Wardale 5AT/ccl_bundle')
  if 'Bundle SHA256: ' in t:
   a=t.index('Bundle SHA256: ');b=t.index('\n',a);t=t[:a]+'Bundle SHA256: '+bundle+'.'+t[b:]
 marker='\n## Patch 0.2.8\n'
 if marker in t:t=t[:t.index(marker)]
 t+=marker+'\n'+patch
 p.write_text(t,encoding='utf-8')
for name in names[:4]:shutil.copy2(ROOT/name,OUT/'Wardale 5AT'/name)
if installed:
 receipt=json.loads((OUT/'installation_receipt.json').read_text(encoding='utf-8-sig'))
 receipt.setdefault('originalInstalledHashes',dict(receipt['installedHashes']))
 for name in names[:4]:
  shutil.copy2(ROOT/name,Path(receipt['destination'])/name)
  receipt['installedHashes'][name]=sha(OUT/'Wardale 5AT'/name)
 (OUT/'installation_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
 manifest=json.loads((OUT/'release_manifest.json').read_text())
 for row in manifest['files']:row['sha256']=sha(OUT/'Wardale 5AT'/row['name'])
 (OUT/'release_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('Current docs/handover updated: 0.2.8 '+state+'.')
