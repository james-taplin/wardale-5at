"""Package the validated repair candidate unchanged; never overwrite a release."""
from pathlib import Path
import datetime
import hashlib
import json
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'build_out/test098_repairs05/Wardale 5AT'
OUT = ROOT / 'build_out/release099'
PACK = OUT / 'Wardale 5AT'
FROZEN = ROOT / 'build_out/release098/Wardale 5AT 0.9.8.zip'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


assert not OUT.exists(), 'Refuse to replace an existing release directory'
frozen_hash = '520f06c304a35921ee4877708d88e16d45cc85632cacc5a325fade7689cdcd97'
assert sha(FROZEN) == frozen_hash
bundle_hash = '674418faa4817ae404eb04569212b4e3cee83ebe3390fb0e6a15e2c2c90bd8f2'
assert sha(SOURCE / 'ccl_bundle') == bundle_hash

# Bind carried-forward validation to the exact candidate being packaged.
audit1_path = ROOT / 'build_out/test098_repairs02/strict-repair-audit.json'
audit2_path = SOURCE.parent / 'protected-whistle-audit.json'
audit1 = json.loads(audit1_path.read_text())
audit2 = json.loads(audit2_path.read_text())
assert audit1['checks'] == 2317 and audit1['failures'] == 0
assert audit2['checks'] == 74 and audit2['failures'] == 0
assert audit1['candidate_sha256'] == sha(Path(audit2['baseline']))
assert audit2['candidate_sha256'] == bundle_hash
assert 'TOTAL 1896 checks; 0 failures' in (SOURCE.parent / 'validation.txt').read_text()
assert 'warnings: 0' in (SOURCE.parent / 'build_report.txt').read_text()
checks_root = ROOT / 'reference/cp85_live_probe_20261019'
for name, summary in [
    ('combined-ladder-native/ladder-ownership098.txt', 'Checks: 23; failures: 0'),
    ('whistle-final-native-physics/walking-cab098.txt', 'Checks: 20; failures: 0'),
    ('whistle-source-native/native-whistle-return098.txt', 'Checks: 16; exit code: 0'),
]:
    assert summary in (checks_root / name).read_text(), name

source_files = {p.relative_to(SOURCE).as_posix(): sha(p)
                for p in SOURCE.rglob('*') if p.is_file()}
assert len(source_files) == 41
original_install = json.loads((checks_root / 'installation-receipt.json').read_text())
for item in original_install['files']:
    if item['file'] != 'Info.json':
        assert source_files[item['file'].replace('\\', '/')] == item['sha256']
info = json.loads((SOURCE / 'Info.json').read_text())
assert info['Id'] == 'PROTO5AT' and info['Version'] == '0.9.9'
assert info['Requirements'] == ['DVCustomCarLoader', 'DVCustomLicenses']
assert info['AssemblyName'] == 'Wardale5ATPaints.dll'

shutil.copytree(SOURCE, PACK)
readme = (PACK / 'README.txt').read_text()
assert readme.startswith('WARDALE 5AT 0.9.8 - EXPERIMENTAL')
readme = readme.replace('WARDALE 5AT 0.9.8 - EXPERIMENTAL',
                        'WARDALE 5AT 0.9.9 - EXPERIMENTAL', 1)
readme = readme.replace('The older 40+ km/h crew-clipping report is not claimed fixed.',
    'This update corrects missing native ladder ownership on the locomotive and\n'
    'tender, implicated in the captured cab detachment. Live stationary HUD\n'
    'retention and high-speed cab retention still require gameplay confirmation.')
readme = readme.replace('NEW CONTROLS\n',
    'CHANGES IN 0.9.9\n'
    'Corrected native ladder ownership on the locomotive and tender. Keyboard\n'
    'whistle input now applies torque only while held, with a spring resting at\n'
    'zero. Nine running chuff loops have broader envelopes to reduce competing\n'
    'attacks during crossfades. One-shot chuffs, hooter, UVs, geometry, paints,\n'
    'firing configuration and the existing runtime DLL are preserved.\n\n'
    'Native fixtures passed for ladder ownership and six repeated whistle\n'
    'press/release cycles. Full game keyboard, grab/F4, moving-cab and listening\n'
    'acceptance remain pending. This archive is installable with UMM.\n\n'
    'NEW CONTROLS\n', 1)
(PACK / 'README.txt').write_text(readme, encoding='utf-8')
changelog = (
    'corrected cab and tender ladder ownership to address cab detachment\n'
    'keyboard whistle now spring returns to zero when released\n'
    'reworked running chuffs to reduce doubled beats and artifacts\n'
)
(PACK / 'CHANGELOG.txt').write_text(changelog, encoding='utf-8')
(OUT / 'NEXUS_CHANGELOG.txt').write_text(changelog, encoding='utf-8')

files = sorted(p for p in PACK.rglob('*') if p.is_file())
assert len(files) == 41
assert len(list(PACK.rglob('Info.json'))) == 1
assert len(list(PACK.rglob('*.dll'))) == 1
assert len(list((PACK / 'BuiltinPaints').rglob('skin.json'))) == 6
assert len(list((PACK / 'BuiltinPaints').rglob('*.png'))) == 18
assert not any(p.suffix.lower() in {'.zip', '.cs', '.py', '.ps1', '.log'} for p in files)
assert not any(part in {'Library', 'Temp', 'backups', 'checks', '5ATCabProbe'}
               for p in files for part in p.relative_to(PACK).parts)
changed = [p.relative_to(PACK).as_posix() for p in files
           if sha(p) != source_files[p.relative_to(PACK).as_posix()]]
assert sorted(changed) == ['CHANGELOG.txt', 'README.txt']
assert sha(PACK / 'ccl_bundle') == bundle_hash

archive = OUT / 'Wardale 5AT 0.9.9.zip'
with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for p in files:
        z.write(p, p.relative_to(OUT).as_posix())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert len(z.namelist()) == 41
    assert {name.split('/')[0] for name in z.namelist()} == {'Wardale 5AT'}
    assert json.loads(z.read('Wardale 5AT/Info.json'))['Version'] == '0.9.9'
    for p in files:
        assert hashlib.sha256(z.read(p.relative_to(OUT).as_posix())).hexdigest() == sha(p)
assert sha(FROZEN) == frozen_hash
assert all(sha(SOURCE / name) == h for name, h in source_files.items())

record = dict(
    version='0.9.9', timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    status='UMM archive verified; live gameplay acceptance pending',
    archive_ready=True, game_acceptance_pending=True, uploaded=False,
    method='Package exact validated repair candidate; no Unity rebuild or runtime changes',
    source=str(SOURCE), source_payload_files=41, package_files=41,
    changed_from_source=changed,
    bundle_sha256=bundle_hash, runtime_sha256=sha(PACK / 'Wardale5ATPaints.dll'),
    prior_validation=dict(authoring_checks=1896, authoring_failures=0, authoring_warnings=0,
        protected_content_checks=[2317, 74], protected_content_failures=0,
        native_ladder_checks=23, native_whistle_physics_checks=20,
        native_whistle_binding_checks=16, native_failures=0,
        note='Existing evidence bound to the unchanged candidate; tests not rerun during packaging'),
    archive=dict(path=str(archive), bytes=archive.stat().st_size, sha256=sha(archive)),
    frozen098=dict(path=str(FROZEN), sha256=sha(FROZEN), unchanged=True),
    limitations=[
        'Full game stationary F4 retention, high-speed carry, keyboard/grab/F4 release and listening acceptance pending',
        'No gameplay, performance, VR or save-migration result inferred from ZIP checks',
        'Preserved tested bundle retains embedded CustomCarPack version 0.9.8; UMM release manifest is 0.9.9',
        'Temporary separate Cab Probe is not included in the release archive',
    ],
    files=[dict(path=p.relative_to(PACK).as_posix(), bytes=p.stat().st_size, sha256=sha(p))
           for p in files],
)
(OUT / 'release-validation.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
print(json.dumps({k: record[k] for k in ['version', 'status', 'archive', 'bundle_sha256']}, indent=2))
