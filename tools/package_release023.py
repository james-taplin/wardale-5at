"""Package only the sealed and installed label/name correction; preserve separate helpers and skins."""
from pathlib import Path
import hashlib,json,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release023_nose_labels_names';PACK=OUT/'Wardale 5AT'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
manifest=json.loads((OUT/'release_manifest.json').read_text())
receipt=json.loads((OUT/'installation_receipt.json').read_text(encoding='utf-8-sig'))
assert manifest['version']==receipt['version']=='0.2.3'
for row in manifest['files']:
    assert sha(PACK/row['name'])==row['sha256']
    assert sha(Path(receipt['destination'])/row['name'])==row['sha256']
    assert receipt['installedHashes'][row['name']].lower()==row['sha256']
    assert sha(Path(receipt['backup'])/row['name'])==receipt['previousHashes'][row['name']].lower()
for folder,row in json.loads((ROOT/'reference/cp45_before_nose_labels_names/untouched_packages.json').read_text()).items():
    path=Path(folder)
    assert path.exists()==row['exists']
    assert {str(p.relative_to(path)):sha(p) for p in sorted(path.rglob('*')) if p.is_file()}==row['files'],folder
archive=OUT/'Wardale-5AT-0.2.3.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for row in manifest['files']:z.write(PACK/row['name'],PACK.name+'/'+row['name'])
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert len(z.namelist())==9
    for row in manifest['files']:assert hashlib.sha256(z.read(PACK.name+'/'+row['name'])).hexdigest()==row['sha256']
(OUT/'package-receipt.json').write_text(json.dumps(dict(version='0.2.3',path=str(archive),sha256=sha(archive),mainInstalledFilesVerified=9,backupFilesVerified=9,sourceSkinPacksUntouched=True,installedHelpersUntouched=True,geometryChanged=False,texturesChanged=False,noseSurfaceChanged=False,savesModified=False,gameAcceptance='Radio naming and cab occlusion pending next launch; nose outdoor comparison pending'),indent=2))
print('Verified installed pack, nine-file previous backup, source skins and both helper directories. Archive:',archive)
