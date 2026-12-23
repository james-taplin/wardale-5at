"""Package the accepted AO/cab update without rebuilding its tested bundle."""
from pathlib import Path
import datetime
import hashlib
import json
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'build_out/cab102_candidate/Wardale 5AT'
BASE = ROOT / 'build_out/release100_beta'
OUT = ROOT / 'build_out/release101_beta'
PACK = OUT / 'Wardale 5AT'
INSTALLED = Path(r'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT')
VERSION = '1.0.1-beta'
BUNDLE = 'f68bee6b69e6e79513b8b0b524293a8fed92c63349033e20aa2eedab587efa08'
RUNTIME = '2c16e50c09490eeaf54c1a00efc8b8fd8365c38ac598da483faf2ac8b4061f67'
BETA_ZIP = '5abf665e17919dbe7ccb9b62f8ae7c1bbbffcd4a991ac22cbb2f05b6259071c4'
CHANGES = '''restrained geometry ambient occlusion throughout the cab body tender and running gear
brake levers no longer obstruct each other at full travel
larger grab areas across both brake levers
reduced green indicator glare with fuel cut unchanged
sander label moved to the floor behind the pedal
worn black and white striped sander pedal
'''


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def inventory(folder):
    return {p.relative_to(folder).as_posix(): sha(p)
            for p in sorted(folder.rglob('*')) if p.is_file()}


def main():
    assert not OUT.exists(), 'Refuse to overwrite a release'
    previous = read_json(BASE / 'release-validation.json')
    original_zip = Path(previous['archive']['path'])
    assert sha(original_zip) == previous['archive']['sha256'] == BETA_ZIP
    old = {r['path']: r['sha256'] for r in previous['files']}
    assert inventory(BASE / 'Wardale 5AT') == old and len(old) == 46
    source_files = inventory(SOURCE)
    installed_files = inventory(INSTALLED)
    assert source_files['ccl_bundle'] == installed_files['ccl_bundle'] == BUNDLE
    assert source_files['Wardale5ATPaints.dll'] == installed_files['Wardale5ATPaints.dll'] == RUNTIME
    assert len(source_files) == 44
    assert sorted(source_files.keys() - old.keys()) == ['SHADER_NOTICES.txt']
    removed = sorted(old.keys() - source_files.keys())
    assert removed == ['Wardale 5AT', 'Wardale 5AT.manifest', 'ccl_bundle.manifest']
    assert sorted(k for k in source_files.keys() & old.keys()
                  if source_files[k] != old[k]) == ['ccl_bundle']

    evidence = read_json(SOURCE.parent / 'validation.json')
    installation = read_json(SOURCE.parent / 'installed-verification-20261024.json')
    ao = read_json(ROOT / 'build_out/ao100_candidate/validation.json')
    assert evidence['candidate_sha256'] == installation['installed_sha256'] == BUNDLE
    assert evidence['installed'] and evidence['native_fixture_pass_count'] == 23
    checks = ROOT / 'reference/cp102_cab_controls/review/checks.txt'
    assert sha(checks) == evidence['checks_sha256']
    assert len(checks.read_text().splitlines()) == 23
    assert all(line.startswith('PASS ') for line in checks.read_text().splitlines())
    assert ao['candidate_sha256'] == 'b779a3c88c0d2a1d2b2216d59c1583f17e2bce755cfad59a7a7670c986797037'

    shutil.copytree(SOURCE, PACK)
    info = read_json(PACK / 'Info.json')
    assert info['Id'] == 'PROTO5AT' and info['Version'] == '1.0-beta'
    assert info['Requirements'] == ['DVCustomCarLoader', 'DVCustomLicenses']
    info['Version'] = VERSION
    (PACK / 'Info.json').write_text(json.dumps(info, indent=2) + '\n', encoding='utf-8')
    (PACK / 'CHANGELOG.txt').write_text(CHANGES, encoding='utf-8')
    (OUT / 'NEXUS_CHANGELOG.txt').write_text(CHANGES, encoding='utf-8')
    readme = (PACK / 'README.txt').read_text(encoding='utf-8-sig')
    assert readme.startswith('WARDALE 5AT 1.0-beta\n')
    readme = readme.replace('WARDALE 5AT 1.0-beta\n', 'WARDALE 5AT 1.0.1-beta\n', 1)
    readme = readme.replace('CHANGES FOR 1.0-beta\n',
                            'CHANGES FROM 1.0-beta TO 1.0.1-beta\n' + CHANGES +
                            '\nEARLIER 1.0-beta CHANGES RETAINED\n', 1)
    readme = readme.replace('SANDER is the foot pedal.',
                            'SANDER is the striped foot pedal; its label is on the floor behind it.')
    (PACK / 'README.txt').write_text(readme, encoding='utf-8')
    credits = (PACK / 'AUDIO_CREDITS.txt').read_text(encoding='utf-8-sig')
    assert credits.startswith('WARDALE 5AT 1.0-beta AUDIO SOURCES')
    credits = credits.replace('WARDALE 5AT 1.0-beta AUDIO SOURCES',
                              'WARDALE 5AT 1.0.1-beta AUDIO SOURCES', 1)
    (PACK / 'AUDIO_CREDITS.txt').write_text(credits, encoding='utf-8')

    packed = inventory(PACK)
    changed = sorted(k for k in packed.keys() & old.keys() if packed[k] != old[k])
    assert changed == ['AUDIO_CREDITS.txt', 'CHANGELOG.txt', 'Info.json', 'README.txt', 'ccl_bundle']
    assert packed.keys() == source_files.keys()
    assert len(list(PACK.rglob('Info.json'))) == len(list(PACK.rglob('*.dll'))) == 1
    assert len(list((PACK / 'BuiltinPaints').rglob('skin.json'))) == 6
    assert len(list((PACK / 'Startup Visual Guide').glob('*.png'))) == 9
    assert packed['ccl_bundle'] == BUNDLE and packed['Wardale5ATPaints.dll'] == RUNTIME
    for name in packed:
        assert Path(name).suffix.lower() not in {'.zip', '.cs', '.py', '.ps1', '.log', '.cache', '.shader', '.manifest'}
    archive = OUT / 'Wardale 5AT 1.0.1-beta.zip'
    with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name in sorted(packed):
            z.write(PACK / name, 'Wardale 5AT/' + name)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and len(z.namelist()) == len(packed) == 44
        assert len(set(z.namelist())) == len(z.namelist())
        assert {n.split('/')[0] for n in z.namelist()} == {'Wardale 5AT'}
        assert read_json(PACK / 'Info.json')['Version'] == VERSION
        assert json.loads(z.read('Wardale 5AT/Info.json')) == info
        for name, digest in packed.items():
            assert hashlib.sha256(z.read('Wardale 5AT/' + name)).hexdigest() == digest

    assert inventory(SOURCE) == source_files
    assert inventory(INSTALLED) == installed_files, 'Packaging must not modify installed game'
    assert inventory(BASE / 'Wardale 5AT') == old and sha(original_zip) == BETA_ZIP
    report = dict(version=VERSION, timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        status='Ready with limitations', purpose='Nexus and UMM release ZIP',
        packaged=True, installed=False, uploaded=False, package_files=len(packed),
        source=str(SOURCE), archive=dict(path=str(archive), bytes=archive.stat().st_size, sha256=sha(archive)),
        bundle_sha256=BUNDLE, bundle_crc=evidence['candidate_crc'], runtime_sha256=RUNTIME,
        changed_from_100_beta=changed, added=['SHADER_NOTICES.txt'], removed=removed,
        original_beta_zip_sha256=BETA_ZIP, original_beta_and_staging_unchanged=True,
        installed_files_unchanged=True,
        evidence=dict(cab_native_fixture_checks=23, checks_sha256=sha(checks),
            cab_validation=str(SOURCE.parent / 'validation.json'),
            ao_validation=str(ROOT / 'build_out/ao100_candidate/validation.json'),
            user_acceptance='24 October 2026: all works fine',
            no_gameplay_rebuild=True, exact_tested_bundle=True, new_runtime_tests=False),
        limitations=['Embedded CCL authoring version remains 1.0-pre5; UMM public version is 1.0.1-beta',
            'No new full-world save, physical VR, continuous weather or measured performance acceptance inferred',
            'AO is restrained and fades at distance; costs and coverage caveats remain in cp100 RESULTS',
            'Braking-force investigation remains separate; no brake-force or air-system retune'],
        files=[dict(path=k, bytes=(PACK / k).stat().st_size, sha256=v) for k, v in packed.items()])
    (OUT / 'release-validation.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    (ROOT / 'docs/README_101_BETA.txt').write_text(readme, encoding='utf-8')
    print(json.dumps({k: report[k] for k in ['version', 'status', 'archive', 'package_files', 'changed_from_100_beta']}, indent=2))


if __name__ == '__main__':
    main()
