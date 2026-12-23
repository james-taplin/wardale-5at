"""Package the sealed release; verify deployment/rollback when a receipt exists."""
from pathlib import Path
import hashlib,json,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release0210_model_panel_paint_final';PACK=OUT/'Wardale 5AT'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
manifest=json.loads((OUT/'release_manifest.json').read_text(encoding='utf-8'))
audit=json.loads((OUT/'release-validation.json').read_text(encoding='utf-8'))
assert manifest['version']==audit['version']=='0.2.10' and audit['failures']==0
assert len(manifest['files'])==10 and not (PACK/'License/icon.png').exists()
for row in manifest['files']:assert sha(PACK/row['name'])==row['sha256'],row['name']
installed_receipt=OUT/'installation_receipt.json'
deployment='staged, not installed'
extra={}
if installed_receipt.exists():
 receipt=json.loads(installed_receipt.read_text(encoding='utf-8-sig'))
 assert receipt['version']=='0.2.10' and receipt['filesVerified']==10
 for row in manifest['files']:
  assert sha(Path(receipt['destination'])/row['name'])==row['sha256'],row['name']
  assert receipt['installedHashes'][row['name']].lower()==row['sha256'],row['name']
 for name,value in receipt['previousHashes'].items():assert sha(Path(receipt['backup'])/name)==value.lower(),name
 for folder,row in json.loads((OUT/receipt['untouchedPackagesFile']).read_text(encoding='utf-8-sig')).items():
  path=Path(folder);assert path.exists()==row['exists'],folder
  assert {str(p.relative_to(path)):sha(p) for p in path.rglob('*') if p.is_file()}==row['files'],folder
 deployment='installed'
 extra=dict(installedFilesVerified=10,backupFilesVerified=len(receipt['previousHashes']),separatePackagesUntouched=True)
archive=OUT/'Wardale-5AT-0.2.10.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for row in manifest['files']:z.write(PACK/row['name'],PACK.name+'/'+row['name'])
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None and len(z.namelist())==10
 for row in manifest['files']:assert hashlib.sha256(z.read(PACK.name+'/'+row['name'])).hexdigest()==row['sha256']
(OUT/'package-receipt.json').write_text(json.dumps(dict(version='0.2.10',deploymentState=deployment,path=str(archive),sha256=sha(archive),archiveFilesVerified=10,licenseArtwork=False,runtimeDllAdded=False,inGameAcceptance=audit['inGameAcceptance'],**extra),indent=2),encoding='utf-8')
print('Ten archive entries verified; deployment '+deployment+':',archive)
