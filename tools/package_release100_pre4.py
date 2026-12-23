"""Package the targeted pre4 sound/whistle test; never overwrite or install."""
from pathlib import Path
import datetime
import hashlib
import json
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'build_out/test100_pre04_fix01/Wardale 5AT'
OUT = ROOT / 'build_out/release100_pre4'
PACK = OUT / 'Wardale 5AT'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    assert not OUT.exists(), 'Refuse to replace an existing candidate'
    build = (SOURCE.parent / 'build_report.txt').read_text(encoding='utf-8-sig')
    validation = (SOURCE.parent / 'validation.txt').read_text(encoding='utf-8-sig')
    assert 'EXCEPTION' not in build and '\nFAIL ' not in '\n' + validation
    assert 'warnings: 1' in build and 'UV2 map has 262 entries; 261 meshes used' in build
    for marker in ['native burner sound stages', 'real-pressure pitch .94..1', 'Whistle feel']:
        assert marker.lower() in build.lower(), marker
    identity = json.loads((SOURCE / 'Info.json').read_text())
    assert identity['Id'] == 'PROTO5AT' and identity['Version'] == '1.0-pre4'
    assert identity['Requirements'] == ['DVCustomCarLoader', 'DVCustomLicenses']
    assert sha(SOURCE / 'Wardale5ATPaints.dll') == 'c77f542d5e761b48147179ccd22b3708588f3ed59a9b8e9b3864eece398fb6b0'
    for folder, filename, marker in [
        ('whistle-native', 'whistle-native100-checks.txt', 'failures: 0'),
        ('fan-native', 'fan-native100-checks.txt', 'failures: 0'),
        ('burner-native', 'burner-native-stage-traces.txt', 'failures: 0'),
        ('whistle-control-native', 'walking-cab098.txt', 'failures: 0'),
        ('whole-native', 'whole-native-sim.txt', 'failures: 0'),
        ('original-audio-native', 'original-audio098-checks.txt', 'failures: 0'),
    ]:
        evidence = ROOT / 'reference/cp95_audio_controls' / folder / filename
        assert evidence.is_file(), str(evidence)
        native = evidence.read_text(encoding='utf-8-sig')
        assert marker in native and sha(SOURCE / 'ccl_bundle') in native, str(evidence)
    preservation = json.loads((SOURCE.parent / 'sound-control-preservation.json').read_text())
    assert preservation['failures'] == 0 and preservation['candidate_sha256'] == sha(SOURCE / 'ccl_bundle')
    frozen = ROOT / 'build_out/release100_pre3/Wardale 5AT 1.0-pre3.zip'
    assert sha(frozen) == '03264922a6107311a2f1029b6b1d5a09671292efcb6b4671988fc22782f08782'
    shutil.copytree(SOURCE, PACK)
    for name in ['FEATURES.md', 'POWER_AND_PHYSICS.md', 'HYBRID_ELECTRICS.md', 'BURNER_098.md', 'AUDIO_098.md', 'BUFFERS_098.md']:
        (PACK / name).unlink(missing_ok=True)
    shutil.copyfile(ROOT / 'docs/README_100_PRE.txt', PACK / 'README.txt')
    shutil.copyfile(ROOT / 'docs/AUDIO_CREDITS_100_PRE.txt', PACK / 'AUDIO_CREDITS.txt')
    changes = ('lighter faster whistle pull with quick smooth return to zero\n'
               'louder whistle peak with a smooth top harmonic and lower pitch as pressure falls\n'
               'new mechanical burner start priming ignition firing burning and stop sounds\n'
               'clearer low fan settings with the original sample and unchanged maximum gain\n'
               'startup physics chuffs and every other control unchanged\n')
    (PACK / 'CHANGELOG.txt').write_text(changes)
    (OUT / 'NEXUS_CHANGELOG.txt').write_text(changes)
    files = sorted(p for p in PACK.rglob('*') if p.is_file())
    assert len(list(PACK.rglob('Info.json'))) == 1 and len(list(PACK.rglob('*.dll'))) == 1
    assert len(list((PACK / 'BuiltinPaints').rglob('skin.json'))) == 6
    assert not any(p.suffix.lower() in {'.zip', '.cs', '.py', '.ps1', '.log'} for p in files)
    archive = OUT / 'Wardale 5AT 1.0-pre4.zip'
    with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in files:
            z.write(p, p.relative_to(OUT).as_posix())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and len(z.namelist()) == len(files)
        assert {n.split('/')[0] for n in z.namelist()} == {'Wardale 5AT'}
        for p in files:
            assert hashlib.sha256(z.read(p.relative_to(OUT).as_posix())).hexdigest() == sha(p)
    report = dict(label='1.0-pre4', status='UMM test candidate verified; gameplay and listening acceptance pending',
                  timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), installed=False, uploaded=False,
                  archive=dict(path=str(archive), bytes=archive.stat().st_size, sha256=sha(archive)),
                  bundle_sha256=sha(PACK / 'ccl_bundle'), runtime_sha256=sha(PACK / 'Wardale5ATPaints.dll'),
                  preservation=str(SOURCE.parent / 'sound-control-preservation.json'),
                  files=[dict(path=p.relative_to(PACK).as_posix(), bytes=p.stat().st_size, sha256=sha(p)) for p in files])
    (OUT / 'release-validation.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ['label', 'status', 'archive', 'bundle_sha256']}, indent=2))

if __name__ == '__main__':
    main()
