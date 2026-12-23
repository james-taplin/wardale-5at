"""Package the verified installed fire-view/fuel-warning patch and recheck its rollback."""
from pathlib import Path
import hashlib,json,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release025_single_vehicle_entries';PACK=OUT/'Wardale 5AT'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
manifest=json.loads((OUT/'release_manifest.json').read_text())
receipt=json.loads((OUT/'installation_receipt.json').read_text(encoding='utf-8-sig'))
assert manifest['version']==receipt['version']=='0.2.5'
for row in manifest['files']:
 assert sha(PACK/row['name'])==row['sha256']
 assert sha(Path(receipt['destination'])/row['name'])==row['sha256']
 assert receipt['installedHashes'][row['name']].lower()==row['sha256']
 assert sha(Path(receipt['backup'])/row['name'])==receipt['previousHashes'][row['name']].lower()
for folder,row in json.loads((OUT/receipt['untouchedPackagesFile']).read_text(encoding='utf-8-sig')).items():
 path=Path(folder);assert path.exists()==row['exists']
 assert {str(p.relative_to(path)):sha(p) for p in sorted(path.rglob('*')) if p.is_file()}==row['files'],folder
archive=OUT/'Wardale-5AT-0.2.5.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for row in manifest['files']:z.write(PACK/row['name'],PACK.name+'/'+row['name'])
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None and len(z.namelist())==9
 for row in manifest['files']:assert hashlib.sha256(z.read(PACK.name+'/'+row['name'])).hexdigest()==row['sha256']
(OUT/'package-receipt.json').write_text(json.dumps(dict(version='0.2.5',path=str(archive),sha256=sha(archive),mainInstalledFilesVerified=9,backupFilesVerified=9,separatePackagesUntouched=True,controlsMoved=False,existingTexturesChanged=False,savesModified=False,inGameAcceptance=receipt['inGameAcceptance']),indent=2))
print('Verified archive, installed pack, nine-file previous backup and unchanged separate skins/helpers:',archive)
