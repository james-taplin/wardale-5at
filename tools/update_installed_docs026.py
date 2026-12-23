"""Reconcile deployment prose after verified installation, preserving binary hashes."""
from pathlib import Path
import hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release026_career_integration_final';PACK=OUT/'Wardale 5AT'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest_path=OUT/'release_manifest.json';receipt_path=OUT/'installation_receipt.json'
manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
receipt=json.loads(receipt_path.read_text(encoding='utf-8-sig'));installed=Path(receipt['destination'])
assert receipt['version']==manifest['version']=='0.2.6'
for row in manifest['files']:
 assert sha(PACK/row['name'])==sha(installed/row['name'])==row['sha256'],row['name']
 assert receipt['installedHashes'][row['name']].lower()==row['sha256'],row['name']
for name,value in receipt['previousHashes'].items():assert sha(Path(receipt['backup'])/name)==value.lower(),name
docs=['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','HANDOFF.md','PROGRESS.md','docs/5AT_LOCOMOTIVE_REPORT.md','docs/5AT_OPERATING_GUIDE.md','docs/CLAUDE_REVIEW_REQUEST.md']
note=('Deployment confirmed 12 October 2026: Wardale 5AT 0.2.6 installed at Mods/PROTO 5AT with the game closed. '
      'All ten installed hashes and all nine 0.2.5 rollback hashes verified. '
      'Receipt: build_out/release026_career_integration_final/installation_receipt.json. '
      'Separate helper/skin/dependency packages and global settings are unchanged. '
      'Licence, both-city spawning and ownership transactions still require a fresh game launch.\n')
stage_phrase='0.2.6 is staged, not installed. The game was running during preparation; the installed main pack remains 0.2.5.'
for name in docs:
 p=ROOT/name;t=p.read_text(encoding='utf-8-sig')
 if name=='README.txt':
  t=t.replace('Wardale 5AT 0.2.6 — checkpoint 48 (11 October 2026), STAGED','Wardale 5AT 0.2.6 — checkpoint 48; installed 12 October 2026',1)
  t=t.replace('Not installed: the game is running and installed model remains 0.2.5.','Installed with the game closed; installation_receipt.json verifies ten pack files\nand the nine-file 0.2.5 rollback backup.',1)
 elif name in ['FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','PROGRESS.md']:
  t=t.replace('Checkpoint 48 — 11 October 2026. Wardale 5AT 0.2.6 staged; installed main pack remains 0.2.5.','Checkpoint 48 — 12 October 2026. Wardale 5AT 0.2.6 installed.',1)
 t=t.replace('No 0.2.6 installation receipt exists yet.','Installed hashes/rollback are recorded in installation_receipt.json.')
 t=t.replace('0.2.6 deployment has occurred.','0.2.6 deployment has occurred.')
 t=t.replace(stage_phrase,'0.2.6 was installed with the game closed on 12 October 2026; ten current files and nine rollback files are verified.')
 if name=='HANDOFF.md':
  t=t.replace('Updated 11 October 2026. Checkpoint 48: **Wardale 5AT 0.2.6 staged, NOT installed**. Game running; installed 0.2.5 remains unchanged.','Updated 12 October 2026. Checkpoint 48: **Wardale 5AT 0.2.6 installed** with the game closed; ten installed hashes and the nine-file 0.2.5 backup verified.',1)
  t=t.replace('- Staged candidate:','- Installed release:',1)
  t=t.replace('No 0.2.6 deployment has occurred.','Current receipt: `build_out/release026_career_integration_final/installation_receipt.json`.',1)
  t=t.replace('Prepared deployment: `tools/InstallCareer026.ps1`','Verified deployment: `tools/InstallCareer026.ps1`',1)
 elif name.endswith('5AT_LOCOMOTIVE_REPORT.md'):
  t=t.replace('Model 0.2.6 staged (installed 0.2.5);','Model 0.2.6 installed on 12 October 2026;',1)
  t=t.replace('; no deployment yet. Installed 0.2.5 receipt remains in release025_single_vehicle_entries.','; verified deployment and 0.2.5 rollback are recorded in installation_receipt.json.',1)
 elif name.endswith('5AT_OPERATING_GUIDE.md'):
  t=t.replace('Model 0.2.6 staged; installed main model remains 0.2.5,','Model 0.2.6 installed on 12 October 2026,',1)
  t=t.replace('After 0.2.6 is installed and the game restarted, purchase','With 0.2.6 installed, restart the game and purchase',1)
 elif name.endswith('CLAUDE_REVIEW_REQUEST.md'):
  t=t.replace('staged Wardale 5AT 0.2.6','installed Wardale 5AT 0.2.6',1)
  t=t.replace('The game was running throughout preparation and installed 0.2.5 has not been replaced.','The game was closed for installation on 12 October 2026; all ten installed hashes and nine 0.2.5 rollback files were verified.',1)
  t=t.replace('Mods/PROTO 5AT (0.2.5).','Mods/PROTO 5AT (0.2.6).',1)
  t=t.replace('No 0.2.6 installation receipt exists yet.','Verify installation_receipt.json and the matching ten-file release_manifest.json.',1)
 if '\n## Deployment 12 October 2026\n' not in t:t+='\n## Deployment 12 October 2026\n\n'+note
 p.write_text(t,encoding='utf-8')
for name in docs[:4]:
 shutil.copy2(ROOT/name,PACK/name);shutil.copy2(ROOT/name,installed/name)
receipt['originalInstalledHashes']=receipt['installedHashes'].copy()
for row in manifest['files']:
 value=sha(PACK/row['name']);assert sha(installed/row['name'])==value,row['name']
 if row['name'] not in docs[:4]:assert value==row['sha256'],row['name']
 row['sha256']=value;receipt['installedHashes'][row['name']]=value
manifest['deploymentState']='installed'
receipt['deploymentDocsReconciled']='12 October 2026; documentation-only hash refresh, no binary changes'
manifest_path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
receipt_path.write_text(json.dumps(receipt,indent=2),encoding='utf-8')
for file in ['release-validation.json','review_identity.json']:
 p=OUT/file;data=json.loads(p.read_text(encoding='utf-8'));data['deploymentState']='installed'
 if file=='release-validation.json':data['postInstallDocumentChecks']=4;data['installationReceipt']='installation_receipt.json'
 p.write_text(json.dumps(data,indent=2),encoding='utf-8')
print('Updated current handover/guide/review and four shipped docs; ten hashes reconciled, binary hashes unchanged.')
