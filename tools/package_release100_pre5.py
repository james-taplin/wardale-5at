"""Package the verified pre5 test candidate; never overwrite or install."""
from pathlib import Path
import datetime
import hashlib
import json
import re
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'build_out/test100_pre05_fix03/Wardale 5AT'
OUT = ROOT / 'build_out/release100_pre5'
PACK = OUT / 'Wardale 5AT'
RUNTIME_SHA = '2c16e50c09490eeaf54c1a00efc8b8fd8365c38ac598da483faf2ac8b4061f67'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not OUT.exists(), 'Refuse to replace an existing release candidate'
    build = (SOURCE.parent / 'build_report.txt').read_text(encoding='utf-8-sig')
    validation = (SOURCE.parent / 'validation.txt').read_text(encoding='utf-8-sig')
    assert 'EXCEPTION' not in build and '\nFAIL ' not in '\n' + validation
    assert 'TOTAL 1928 checks; 0 failures' in validation
    assert 'warnings: 1' in build and 'UV2 map has 262 entries; 261 meshes used' in build
    info = json.loads((SOURCE / 'Info.json').read_text())
    assert info['Id'] == 'PROTO5AT' and info['Version'] == '1.0-pre5'
    assert info['Requirements'] == ['DVCustomCarLoader', 'DVCustomLicenses']
    assert sha(SOURCE / 'Wardale5ATPaints.dll') == RUNTIME_SHA
    native = json.loads((ROOT / 'reference/cp97_burner_water/native-validation.json').read_text(encoding='utf-8-sig'))
    bundle_sha = sha(SOURCE / 'ccl_bundle')
    assert native['sha256'] == bundle_sha and native['runtime_sha256'] == RUNTIME_SHA
    expected = {'native-air', 'native-burner', 'native-water', 'native-whole',
                'native-burner-audio', 'native-whistle', 'native-fan', 'native-exhaust'}
    assert {r['check'] for r in native['checks']} == expected
    counts = {}
    for row in native['checks']:
        assert row['passed'] and row['exit_code'] == 0, row
        report = Path(row['report']).read_text(encoding='utf-8-sig')
        assert bundle_sha in report and not re.search(r'^FAIL |^EXCEPTION', report, re.M)
        match = re.search(r'Checks:?\s+(\d+); failures:?\s+0\b', report)
        assert match, row['report']
        counts[row['check']] = int(match[1])
    assert sum(counts.values()) == 1045
    preservation_path = SOURCE.parent / 'burner-water-preservation.json'
    preservation = json.loads(preservation_path.read_text(encoding='utf-8-sig'))
    assert preservation['failures'] == 0 and preservation['candidate_sha256'] == bundle_sha
    assert preservation['baseline_sha256'] == '26c853565d923dbc88688a87da412b484a5f42dd1b96cedc99d52b0557542024'
    windows = json.loads((ROOT / 'reference/cp97_burner_water/window-preservation/window-comparison.json').read_text())
    assert windows['candidate_sha256'] == bundle_sha and windows['baseline_sha256'] == preservation['baseline_sha256']
    assert len(windows['checks']) == 17 and all(row['passed'] for row in windows['checks'])
    frozen = ROOT / 'build_out/release100_pre4/Wardale 5AT 1.0-pre4.zip'
    assert sha(frozen) == '4ee3eb02771a16bcb0d316c450801bb79a5ce39c9f76a529cb780cf4248f63d7'
    assert not (ROOT / 'PROTO 5AT/Assets/5AT/TestWaterGlassPreview.shader').exists()
    shutil.copytree(SOURCE, PACK)
    for name in ['FEATURES.md', 'POWER_AND_PHYSICS.md', 'HYBRID_ELECTRICS.md',
                 'BURNER_098.md', 'AUDIO_098.md', 'BUFFERS_098.md']:
        (PACK / name).unlink(missing_ok=True)
    shutil.copyfile(ROOT / 'docs/README_100_PRE.txt', PACK / 'README.txt')
    shutil.copyfile(ROOT / 'docs/AUDIO_CREDITS_100_PRE.txt', PACK / 'AUDIO_CREDITS.txt')
    changes = ('rebuilt water glass enclosures with native dv liquid glass\n'
               'small main fire can continue with fans off and the damper open\n'
               'failed starts without fan or fuel make a bounded electrical attempt without fuel\n'
               'closing all combustion air quickly extinguishes the oil flame\n'
               'existing sounds whistle controls skins and traction retained\n')
    (PACK / 'CHANGELOG.txt').write_text(changes)
    (OUT / 'NEXUS_CHANGELOG.txt').write_text(changes)
    files = sorted(p for p in PACK.rglob('*') if p.is_file())
    assert len(files) == 36
    assert len(list(PACK.rglob('Info.json'))) == 1 and len(list(PACK.rglob('*.dll'))) == 1
    assert len(list((PACK / 'BuiltinPaints').rglob('skin.json'))) == 6
    assert not any(p.suffix.lower() in {'.zip', '.cs', '.py', '.ps1', '.log', '.cache', '.shader'} for p in files)
    archive = OUT / 'Wardale 5AT 1.0-pre5.zip'
    with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in files:
            z.write(p, p.relative_to(OUT).as_posix())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and len(z.namelist()) == len(files)
        assert {n.split('/')[0] for n in z.namelist()} == {'Wardale 5AT'}
        for p in files:
            assert hashlib.sha256(z.read(p.relative_to(OUT).as_posix())).hexdigest() == sha(p)
    report = dict(label='1.0-pre5', status='UMM test candidate verified; in-game visual and gameplay acceptance pending',
                  timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), installed=False, uploaded=False,
                  archive=dict(path=str(archive), bytes=archive.stat().st_size, sha256=sha(archive)),
                  bundle_sha256=bundle_sha, runtime_sha256=RUNTIME_SHA,
                  authoring_checks=1928, native_checks=counts, preservation=str(preservation_path),
                  limits='Native benches do not establish complete CCL world import, final vanilla shader appearance, live audio mix or full-world save/movement acceptance.',
                  files=[dict(path=p.relative_to(PACK).as_posix(), bytes=p.stat().st_size, sha256=sha(p)) for p in files])
    (OUT / 'release-validation.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ['label', 'status', 'archive', 'bundle_sha256']}, indent=2))


if __name__ == '__main__':
    main()
