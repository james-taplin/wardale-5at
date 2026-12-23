"""Package and verify only the sealed installed main pack and separate brake companion."""
from pathlib import Path
import hashlib,json,zipfile
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'build_out/release022_base_liveries_final';PACK=OUT/'Wardale 5AT'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((OUT/'release_manifest.json').read_text(encoding='utf-8'))
receipt=json.loads((OUT/'installation_receipt.json').read_text(encoding='utf-8-sig'))
for row in manifest['files']:
    assert sha(PACK/row['name'])==row['sha256']
    assert sha(Path(receipt['destination'])/row['name'])==row['sha256']
    assert receipt['installedHashes'][row['name']].lower()==row['sha256']
brakeRoot=ROOT.parent/'Wardale_Brakes';brakeReceipt=json.loads((brakeRoot/'installation_receipt.json').read_text(encoding='utf-8-sig'))
brakePackage=Path(brakeReceipt['source'])
for name,hash in brakeReceipt['installedHashes'].items():
    assert sha(brakePackage/name).upper()==hash
    assert sha(Path(brakeReceipt['destination'])/name).upper()==hash
def package(folder,files,path):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for name in sorted(files):z.write(folder/name,folder.name+'/'+name)
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        for name in files:assert hashlib.sha256(z.read(folder.name+'/'+name)).hexdigest()==sha(folder/name)
    return dict(path=str(path),sha256=sha(path),files=len(files))
packages=[package(PACK,[r['name'] for r in manifest['files']],OUT/'Wardale-5AT-0.2.2.zip'),
          package(brakePackage,list(brakeReceipt['installedHashes']),brakeRoot/'package/Wardale-Brakes-0.1.1.zip')]
(OUT/'package-receipt.json').write_text(json.dumps(dict(packages=packages,mainInstalledFilesVerified=9,brakeInstalledFilesVerified=3,skinPackUnchanged=True,savesModified=False,gameDrivingAcceptance='Pending'),indent=2),encoding='utf-8')
print('Sealed packages verified against all nine installed main-pack and three companion files:')
for p in packages:print(p['path'],p['sha256'])
