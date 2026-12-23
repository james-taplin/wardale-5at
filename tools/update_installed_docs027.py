"""Reconcile deployment prose after the verified geometry installation."""
from pathlib import Path
import hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release027_cab_joints';PACK=OUT/'Wardale 5AT'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest_path=OUT/'release_manifest.json';receipt_path=OUT/'installation_receipt.json'
manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
receipt=json.loads(receipt_path.read_text(encoding='utf-8-sig'));installed=Path(receipt['destination'])
assert receipt['version']==manifest['version']=='0.2.7' and receipt['gameWasClosed']
for row in manifest['files']:
 assert sha(PACK/row['name'])==sha(installed/row['name'])==row['sha256'],row['name']
 assert receipt['installedHashes'][row['name']].lower()==row['sha256'],row['name']
for name,value in receipt['previousHashes'].items():assert sha(Path(receipt['backup'])/name)==value.lower(),name
docs=['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','HANDOFF.md','PROGRESS.md','docs/5AT_LOCOMOTIVE_REPORT.md','docs/5AT_OPERATING_GUIDE.md','docs/CLAUDE_REVIEW_REQUEST.md']
note=('Deployment confirmed 12 October 2026: Wardale 5AT 0.2.7 installed at Mods/PROTO 5AT with the game closed. '
      'All ten installed hashes and all ten 0.2.6 rollback hashes verified. '
      'Receipt: build_out/release027_cab_joints/installation_receipt.json. '
      'Cab-frame/backhead joints and the window mount are corrected, ignition plaque removed, physical control positions and UVs retained. '
      'No binary changes during this documentation reconciliation. Other mods, repaint packages, settings and saves are preserved. '
      'Next-game inspection of the reported joints remains pending.\n')
for name in docs:
 p=ROOT/name;t=p.read_text(encoding='utf-8-sig')
 t=t.replace('0.2.7 is staged, not installed; the running game retains verified 0.2.6.', '0.2.7 was installed with the game closed on 12 October 2026; ten installed files and ten 0.2.6 rollback files are verified.')
 t=t.replace('No 0.2.7 installation receipt yet.', 'Installed hashes and rollback are recorded in installation_receipt.json.')
 if name=='README.txt':
  t=t.replace('Wardale 5AT 0.2.7 — checkpoint 49 (12 October 2026), STAGED', 'Wardale 5AT 0.2.7 — checkpoint 49; installed 12 October 2026',1)
  t=t.replace('Installed game pack remains 0.2.6; close the game before replacing it.', 'Installed with the game closed; installation_receipt.json verifies ten current\nfiles and the ten-file 0.2.6 rollback backup.',1)
  t=t.replace('Prepared installer:', 'Verified installer:',1)
 elif name in ['FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','PROGRESS.md']:
  t=t.replace('Checkpoint 49 — 12 October 2026. Wardale 5AT 0.2.7 staged; installed 0.2.6 remains.', 'Checkpoint 49 — 12 October 2026. Wardale 5AT 0.2.7 installed.',1)
 if name=='HANDOFF.md':
  t=t.replace('Checkpoint 49: **Wardale 5AT 0.2.7 staged, not installed**. Game running; installed 0.2.6 is untouched.', 'Checkpoint 49: **Wardale 5AT 0.2.7 installed** with the game closed. Ten installed hashes and the ten-file 0.2.6 rollback backup verified.',1)
  t=t.replace('Candidate `build_out/release027_cab_joints`;', 'Installed release `build_out/release027_cab_joints`; installation_receipt.json records deployment/rollback;',1)
  t=t.replace('Prepared geometry deployment:', 'Verified geometry deployment:',1)
 elif name.endswith('5AT_LOCOMOTIVE_REPORT.md'):
  t=t.replace('Model 0.2.7 staged; installed 0.2.6;', 'Model 0.2.7 installed on 12 October 2026;',1)
  t=t.replace('Latest candidate: build_out/release027_cab_joints; not installed. The 0.2.6 deployment receipt remains in release026_career_integration_final.', 'Latest installed release: build_out/release027_cab_joints; installation_receipt.json records the ten-file 0.2.6 rollback.',1)
 elif name.endswith('5AT_OPERATING_GUIDE.md'):
  t=t.replace('Model 0.2.7 staged (installed model remains 0.2.6),', 'Model 0.2.7 installed on 12 October 2026,',1)
 elif name.endswith('CLAUDE_REVIEW_REQUEST.md'):
  t=t.replace('staged Wardale 5AT 0.2.7 cab geometry correction', 'installed Wardale 5AT 0.2.7 cab geometry correction',1)
  t=t.replace('Installed: B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT (0.2.6).','Installed: B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT (0.2.7).',1)
  t=t.replace('The game was closed for installation on 12 October 2026; all ten installed hashes and nine 0.2.5 rollback files were verified.', '0.2.7 was installed with the game closed on 12 October 2026; all ten installed hashes and ten 0.2.6 rollback files were verified.',1)
 if '\n## Deployment 0.2.7 — 12 October 2026\n' not in t:t+='\n## Deployment 0.2.7 — 12 October 2026\n\n'+note
 p.write_text(t,encoding='utf-8')
for name in docs[:4]:
 shutil.copy2(ROOT/name,PACK/name);shutil.copy2(ROOT/name,installed/name)
receipt['originalInstalledHashes']=receipt['installedHashes'].copy()
for row in manifest['files']:
 value=sha(PACK/row['name']);assert sha(installed/row['name'])==value,row['name']
 if row['name'] not in docs[:4]:assert value==row['sha256'],row['name']
 row['sha256']=value;receipt['installedHashes'][row['name']]=value
manifest['deploymentState']='installed'
receipt['deploymentDocsReconciled']='12 October 2026; four documents refreshed, all binary hashes unchanged'
manifest_path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
receipt_path.write_text(json.dumps(receipt,indent=2),encoding='utf-8')
for file in ['release-validation.json','review_identity.json']:
 p=OUT/file;data=json.loads(p.read_text(encoding='utf-8'));data['deploymentState']='installed'
 if file=='release-validation.json':data['postInstallDocumentChecks']=4;data['installationReceipt']='installation_receipt.json'
 p.write_text(json.dumps(data,indent=2),encoding='utf-8')
print('Current docs/handover/guide/review reconciled; ten installed hashes verified, binary hashes unchanged.')
