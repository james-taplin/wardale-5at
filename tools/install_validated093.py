"""Install the explicit 0.9.3 candidate after the caller checks game closure."""
from pathlib import Path
import datetime
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build_out/release093_casings_cold_lights'
MODS = Path('B:/SteamLibrary/steamapps/common/Derail Valley/Mods')
DEST = MODS / 'PROTO 5AT'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

manifest = json.loads((OUT / 'candidate_sha256.json').read_text())
assert sha(OUT / manifest['archive']['path']) == manifest['archive']['sha256']
for record in manifest['files']:
    assert sha(OUT / record['path']) == record['sha256'], record['path']
assert json.loads((DEST / 'Info.json').read_text(encoding='utf-8-sig'))['Version'] == '0.9.2'
assert sha(DEST / 'ccl_bundle') == '4dfe49b6174a6e3cb47dd36d5e94a775d751d288acce08a57386539e531c6c44'

protected = {}
for folder in ['5AT_SOL_Liveries_4K', '5AT_Wardale_Liveries', 'Wardale_Brakes']:
    for path in sorted((MODS / folder).rglob('*')):
        if path.is_file():
            protected[path.relative_to(MODS).as_posix()] = sha(path)
before = {p.relative_to(DEST).as_posix(): sha(p) for p in DEST.rglob('*') if p.is_file()}
for record in manifest['files']:
    source = OUT / record['path']
    target = DEST / source.relative_to(OUT / manifest['package'])
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    assert sha(target) == record['sha256'], str(target)
for relative, expected in protected.items():
    assert sha(MODS / relative) == expected, relative

receipt = {
    'timestamp_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'version': '0.9.3', 'previous_version': '0.9.2', 'destination': str(DEST),
    'bundle_sha256': sha(DEST / 'ccl_bundle'),
    'files_verified': manifest['files'], 'previous_installed_hashes': before,
    'optional_mods_unchanged': protected, 'no_new_backup_created': True,
    'existing_previous_package': 'build_out/release092_native_states_final/PROTO5AT-0.9.2-candidate.zip',
    'game_launch_performed': False, 'game_acceptance_pending': True,
    'documentation_status': 'Initial exact candidate install; current installation notes will be synchronized separately.'
}
(OUT / 'installation_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(f'Installed 0.9.3: {len(manifest["files"])} package files verified; {len(protected)} optional-pack files unchanged.')
