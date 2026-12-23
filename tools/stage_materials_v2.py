"""Seal the already validated material release for the guarded installer."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/test23_cab_materials'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
audit=json.loads((OUT/'cab_materials_export_audit.json').read_text())
assert audit['failures']==0
assert audit['bundle_sha256']==sha(OUT/'PROTO 5AT/ccl_bundle')
assert 'TOTAL 1337 checks; 0 failures' in (OUT/'validation.txt').read_text()
cab=(ROOT/'renders/cab_materials_v2/unity_previews/material_review_checks.txt').read_text()
ext=(ROOT/'build_out/cp33_exterior_liveries/checks.txt').read_text()
assert 'Checks:' in cab and 'FAIL ' not in cab and 'In-game acceptance pending' in cab
assert 'exit code: 0' in ext and 'FAIL ' not in ext
skin_report=json.loads((ROOT/'renders/exterior_liveries_v2/package_validation.json').read_text())
assert skin_report['failures']==0
skins=ROOT/'build_out/5AT_Exterior_Liveries_4K_v1.0.1/5AT_Exterior_Liveries_4K'
for name,digest in skin_report['files'].items():assert sha(skins/name)==digest
files=[]
for folder in (OUT/'PROTO 5AT',skins):
    for p in folder.rglob('*'):
        if p.is_file():files.append(dict(source=str(p.relative_to(ROOT)),target=str(Path(folder.name)/p.relative_to(folder)),sha256=sha(p)))
result=dict(model_version='0.1.22',skin_version='1.0.1',files=files,
            status='Staged; in-game visual acceptance pending',
            validation=dict(bundle_checks=len(audit['checks']),native_cab=cab.splitlines()[-1],native_exterior=ext.splitlines()[-1]))
(OUT/'release_manifest.json').write_text(json.dumps(result,indent=2))
print('Sealed',len(files),'release files. No deployment.')
