"""Package validated candidate and current docs without installing game files."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil
import zipfile

root = Path(__file__).resolve().parents[1]
release = root / 'build_out/release092_native_states_final'
pack = release / 'Wardale 5AT'
assert json.loads((pack/'Info.json').read_text())['Version'] == '0.9.2'
assert not list(pack.rglob('*.dll')), 'Candidate must contain no runtime DLL'
for name in ['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:
    shutil.copyfile(root/name, pack/name)
shutil.copyfile(root/'HANDOFF.md', release/'HANDOFF.md')

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

baseline = json.loads((root/'reference/cp57_baseline091/installed_hashes.json').read_text())
for directory, files in baseline.items():
    for name, digest in files.items():
        assert sha(Path(directory)/name) == digest, 'Installed file changed: '+name

raw = json.loads((release/'checks/raw-exported-audit.json').read_text())
assert raw['failures'] == 0 and raw['sha256'] == sha(pack/'ccl_bundle')
required = {
    'checks/Glass/native-glass-checks.txt':'Checks: 25; failures: 0',
    'checks/Sounds/control-sound-checks.txt':'Checks: 581; exit code: 0',
    'checks/Transitions/native_state_handler_transitions.txt':'checks: 8754; failures: 0',
    'validation.txt':'TOTAL 1797 checks; 0 failures',
    'native-state-assets-checks.txt':'Checks: 324; exit code: 0',
}
for file, marker in required.items():
    assert marker in (release/file).read_text(), 'Missing successful evidence: '+file
archive = release/'PROTO5AT-0.9.2-candidate.zip'
files = sorted(p for p in pack.rglob('*') if p.is_file())
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for path in files:
        z.write(path, 'PROTO 5AT/'+path.relative_to(pack).as_posix())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for path in files:
        assert hashlib.sha256(z.read('PROTO 5AT/'+path.relative_to(pack).as_posix())).hexdigest() == sha(path)
report = {
    'timestamp_utc':datetime.now(timezone.utc).isoformat(), 'version':'0.9.2',
    'status':'candidate authoring/export/native fixtures complete; live acceptance pending',
    'installed_version':'0.9.1', 'installed_files_unchanged':sum(map(len,baseline.values())),
    'bundle_sha256':sha(pack/'ccl_bundle'), 'archive_sha256':sha(archive),
    'checks':{'build':1797,'exported_states':324,'base_paints':54,'catalogue':32,'career':16,'renderer_partition':1031,'native_glass':25,'native_source_appearance_cycles':8754,'native_source_sound_binding':581,'raw_exported_audit':1380},
    'failed_attempts_retained':'checks/failed_attempts_20261013',
    'preview_scope':'nine inspected Unity source-prefab images; not game screenshots',
    'runtime_acceptance_pending':['sand can with base and optional skins','physical explosion and shards','streaming and exploded save/reload','repair in game','audible control quality/volume'],
    'native_limitation':'Engine exploded flag does not automatically propagate to tender. No second physical blast/helper DLL added.',
    'no_installation_performed':True,
}
(release/'release-validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
manifest = {'pack_files':{str(p.relative_to(pack)):sha(p) for p in files},'archive':{'name':archive.name,'sha256':sha(archive)},'handoff_sha256':sha(release/'HANDOFF.md')}
(release/'candidate_sha256.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(json.dumps({'archive':str(archive),'archive_bytes':archive.stat().st_size,'archive_sha256':sha(archive),'installed_files_unchanged':report['installed_files_unchanged']},indent=2))
