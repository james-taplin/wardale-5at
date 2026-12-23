"""Seal and archive validated staged native CCL pack; never installs."""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[1];O=R/'build_out/release0211_undercarriage_final';P=O/'Wardale 5AT'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=json.loads((O/'release-validation.json').read_text())
assert v['version']=='0.2.11' and v['failures']==0 and v['deploymentState']=='staged, installed 0.2.10 untouched'
assert v['bundleSha256']==sha(P/'ccl_bundle')
names=['ccl_bundle','ccl_bundle.manifest','Info.json','Wardale 5AT','Wardale 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','License/license.json']
assert sorted(str(p.relative_to(P)).replace('\\','/') for p in P.rglob('*') if p.is_file())==sorted(names)
for name in names[5:9]:assert (R/name).read_bytes()==(P/name).read_bytes(),name
receipt=json.loads((R/'build_out/release0210_model_panel_paint_final/installation_receipt.json').read_text(encoding='utf-8-sig'))
for name,value in receipt['installedHashes'].items():assert sha(Path(receipt['destination'])/name)==value.lower(),name+' installed baseline changed'
rows=[dict(name=name,sha256=sha(P/name)) for name in names]
(O/'release_manifest.json').write_text(json.dumps(dict(version='0.2.11',files=rows),indent=2),encoding='utf-8')
archive=O/'Wardale-5AT-0.2.11.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for row in rows:z.write(P/row['name'],P.name+'/'+row['name'])
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None and len(z.namelist())==10
 for row in rows:assert hashlib.sha256(z.read(P.name+'/'+row['name'])).hexdigest()==row['sha256']
(O/'package-receipt.json').write_text(json.dumps(dict(version='0.2.11',deploymentState=v['deploymentState'],path=str(archive),sha256=sha(archive),archiveFilesVerified=10,installedBaselineFilesVerified=10,runtimeDllAdded=False,liveAcceptance=v['liveAcceptance']),indent=2),encoding='utf-8')
print('Verified ten-file 0.2.11 archive; installed 0.2.10 untouched:',archive)
