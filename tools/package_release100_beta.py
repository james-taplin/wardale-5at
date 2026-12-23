"""Promote the accepted pre5 payload to a Nexus/UMM beta without rebuilding it."""
from pathlib import Path
import datetime
import hashlib
import json
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'build_out/release100_pre5/Wardale 5AT'
OUT = ROOT / 'build_out/release100_beta'
PACK = OUT / 'Wardale 5AT'
VERSION = '1.0-beta'
IMAGES = [
    ('a.png', 1020, '1 MAIN breaker'),
    ('b.png', 1032, '1A headlights and 1B panel controls'),
    ('c.png', 1021, '2 tender fuel master'),
    ('d.png', 1024, '3 blower fans'),
    ('e.png', 1023, '4 burner start and 5 confirm flame'),
    ('f.png', 1027, '6 boiler pressure and 7 auxiliaries'),
    ('g.png', 1028, '8 atomiser'),
    ('h.png', 1029, '9 oil feed'),
    ('i.png', 1031, '10 stop electric starter'),
]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not OUT.exists(), 'Refuse to overwrite a release'
    previous = json.loads((SOURCE.parent / 'release-validation.json').read_text(encoding='utf-8-sig'))
    assert previous['label'] == '1.0-pre5' and previous['installed']
    assert previous['archive']['sha256'] == sha(Path(previous['archive']['path'])) == '688076be5d1a39d1a416dd7fa5c09bc1a1f29b2970f2a74e19f918363a4e2e13'
    old = {r['path']: r['sha256'] for r in previous['files']}
    assert len(old) == 36
    assert set(old) == {p.relative_to(SOURCE).as_posix() for p in SOURCE.rglob('*') if p.is_file()}
    assert all(sha(SOURCE / name) == h for name, h in old.items())
    evidence = json.loads((ROOT / 'reference/cp97_burner_water/native-validation.json').read_text(encoding='utf-8-sig'))
    assert evidence['sha256'] == previous['bundle_sha256'] and evidence['runtime_sha256'] == previous['runtime_sha256']
    assert len(evidence['checks']) == 8 and all(r['passed'] and r['exit_code'] == 0 for r in evidence['checks'])
    protection = json.loads(Path(previous['preservation']).read_text())
    assert protection['failures'] == 0 and protection['candidate_sha256'] == previous['bundle_sha256']

    # The established release099 packaging method preserves the accepted bundle
    # build tag while UMM Info.json supplies the public release version. Never
    # mutate/re-export accepted gameplay assets just to alter their authoring tag.
    shutil.copytree(SOURCE, PACK)
    info = json.loads((PACK / 'Info.json').read_text())
    assert info['Id'] == 'PROTO5AT' and info['Version'] == '1.0-pre5'
    assert info['Requirements'] == ['DVCustomCarLoader', 'DVCustomLicenses']
    info['Version'] = VERSION
    (PACK / 'Info.json').write_text(json.dumps(info, indent=2) + '\n')

    readme = (ROOT / 'docs/README_100_PRE.txt').read_text(encoding='utf-8-sig')
    assert readme.startswith('WARDALE 5AT 1.0-pre5 - TEST BUILD')
    readme = readme.replace('WARDALE 5AT 1.0-pre5 - TEST BUILD', 'WARDALE 5AT 1.0-beta', 1)
    readme = readme.replace('QUICK START FROM COLD\n',
        'QUICK START FROM COLD\n'
        'Keep the locomotive secured while raising steam. Check that boiler water\n'
        'is visible in the glasses and that the tender has water and fuel.\n'
        'The images in Startup Visual Guide are ordered a through i by their\n'
        'printed steps. Use the additional checks below alongside those images.\n')
    readme = readme.replace('Set BLOWER FANS around 30 percent.',
        'Set BLOWER FANS around 50 percent as a starting point.')
    readme = readme.replace('around 8 percent. The electric starter and main steam-atomised burner are\n',
        'until the fuel-flow dial reads about 10 L/min for initial steam raising.\n'
        '   Adjust this starting setting as needed. The electric starter and main are\n')
    readme = readme.replace('around 50 percent as a starting point. Press BURNER once.',
        'around 50 percent as a starting point. Make sure\n'
        '   DAMPER is open and BLOWDOWN is closed. Press BURNER once.')
    readme = readme.replace('The buzzer is a manually selected warning signal, not an automatic fault alarm.',
        'The buzzer is a manually selected warning signal, not an automatic fault alarm.\n'
        'Normally leave BUZZER off; use it when a warning signal is wanted.')
    readme = readme.replace('WHAT THE CONTROLS AND GAUGES MEAN\n',
        'BEFORE MOVING\n'
        'At about 45 psi (3 bar gauge), the atomiser handover can begin. This is\n'
        'not full working pressure. Enable steam auxiliaries as steam permits;\n'
        'confirm actual air pressure and charging rather than only the ON lamps.\n'
        'Train brakes must be CUT IN: brake cutout OFF means CUT IN. Allow the\n'
        'brake pipe to charge with the train-brake control released, then check\n'
        'that brakes release. Release the handbrake when ready to move.\n'
        'Open cylinder cocks for the initial movement while clearing condensation,\n'
        'then close them once the cylinders have cleared. Monitor boiler water\n'
        'and use INJECTOR as needed. Keep BLOWDOWN closed unless deliberately used.\n\n'
        'WHAT THE CONTROLS AND GAUGES MEAN\n')
    readme = readme.replace('NEW IN THIS TEST BUILD', 'CHANGES FOR 1.0-beta')
    readme = readme.replace('Earlier pre4 changes retained below\n', '')
    # This is a public beta, not a claim of final universal acceptance.
    readme = readme.replace('AUDIO AND TESTING', 'AUDIO AND BETA FEEDBACK')
    (PACK / 'README.txt').write_text(readme, encoding='utf-8')
    credits = (PACK / 'AUDIO_CREDITS.txt').read_text(encoding='utf-8-sig')
    (PACK / 'AUDIO_CREDITS.txt').write_text(credits.replace('1.0-pre5 AUDIO', '1.0-beta AUDIO', 1), encoding='utf-8')
    changes = ('new chuffs with sharper steam hiss and richer running sound\n'
               'richer single note hooter with pressure response and a smooth top harmonic\n'
               'lighter whistle control with quick return to zero\n'
               'distinct burner start priming ignition firing burning and stop sounds\n'
               'improved low fan response\n'
               'failed starts consume battery power without admitting fuel\n'
               'small main fire can continue with fans off and the damper open\n'
               'closing all combustion air quickly extinguishes the oil flame\n'
               'rebuilt water glass enclosures with native dv liquid glass\n'
               'clearer cab labels and corrected native servicing\n'
               'updated startup instructions and illustrated guide included\n')
    (PACK / 'CHANGELOG.txt').write_text(changes)
    (OUT / 'NEXUS_CHANGELOG.txt').write_text(changes)
    guide = PACK / 'Startup Visual Guide'
    guide.mkdir()
    image_records = []
    for name, number, caption in IMAGES:
        original = Path(r'C:\Users\USER\Pictures\Screenshots') / f'Screenshot ({number}).png'
        shutil.copyfile(original, guide / name)
        assert sha(original) == sha(guide / name)
        image_records.append(dict(file=name, caption=caption, source=str(original), sha256=sha(original)))
    index = ('WARDALE 5AT STARTUP VISUAL GUIDE\n\n'
             'View a.png through i.png in alphabetical order. Their order follows\n'
             'the printed step numbers, not the original screenshot filenames.\n'
             'These are the author\'s original annotated images, unchanged.\n\n')
    index += '\n'.join(f'{r["file"]}  {r["caption"]}' for r in image_records)
    index += ('\n\nBefore ignition check boiler water, open DAMPER and close BLOWDOWN.\n'
              'Open the tender fuel master and confirm FUEL CUT goes out.\n'
              'Before stopping the starter, allow at least ten seconds of stable\n'
              'main firing with ATOMISER and OIL FEED set; confirm the fire stays lit.\n'
              'Normally leave BUZZER off. Before moving, cut train brakes IN and\n'
              'allow the pipe to charge. See the main README.txt for full details.\n')
    (guide / 'README.txt').write_text(index)

    files = sorted(p for p in PACK.rglob('*') if p.is_file())
    names = {p.relative_to(PACK).as_posix() for p in files}
    assert len(files) == 46
    assert names - set(old) == {'Startup Visual Guide/README.txt'} | {f'Startup Visual Guide/{r[0]}' for r in IMAGES}
    changed = sorted(name for name, h in old.items() if sha(PACK / name) != h)
    assert changed == ['AUDIO_CREDITS.txt', 'CHANGELOG.txt', 'Info.json', 'README.txt']
    assert sha(PACK / 'ccl_bundle') == previous['bundle_sha256']
    assert sha(PACK / 'Wardale5ATPaints.dll') == previous['runtime_sha256']
    assert len(list(PACK.rglob('Info.json'))) == 1 and len(list(PACK.rglob('*.dll'))) == 1
    assert len(list((PACK / 'BuiltinPaints').rglob('skin.json'))) == 6
    assert not any(p.suffix.lower() in {'.zip', '.cs', '.py', '.ps1', '.log', '.cache', '.shader'} for p in files)
    archive = OUT / 'Wardale 5AT 1.0-beta.zip'
    with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in files:
            z.write(p, p.relative_to(OUT).as_posix())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and len(z.namelist()) == 46
        assert {n.split('/')[0] for n in z.namelist()} == {'Wardale 5AT'}
        assert json.loads(z.read('Wardale 5AT/Info.json'))['Version'] == VERSION
        for p in files:
            assert hashlib.sha256(z.read(p.relative_to(OUT).as_posix())).hexdigest() == sha(p)
    assert sha(Path(previous['archive']['path'])) == previous['archive']['sha256']
    assert all(sha(SOURCE / name) == h for name, h in old.items())
    report = dict(version=VERSION, timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  status='Nexus and UMM beta ZIP verified; accepted gameplay payload unchanged',
                  installed=False, uploaded=False, package_files=len(files), source=str(SOURCE),
                  archive=dict(path=str(archive), bytes=archive.stat().st_size, sha256=sha(archive)),
                  bundle_sha256=sha(PACK / 'ccl_bundle'), runtime_sha256=sha(PACK / 'Wardale5ATPaints.dll'),
                  changed_from_source=changed, visual_guide=image_records,
                  evidence=dict(authoring_checks=1928, native_checks=1045, preservation_checks=8182,
                                failures=0, unchanged_payload=True, fresh_tests_run=False,
                                user_feedback='Successful startup, steam raising/holding, sound and slow battery depletion during repeated attempts/auxiliary use with dynamo off'),
                  limitations=['Embedded CustomCarPack authoring version remains 1.0-pre5; public UMM release version is 1.0-beta',
                               'Quiet fan/entry whoosh was not independently identified; no audio change during packaging',
                               'No additional full-world save, VR or damage-lifecycle acceptance inferred'],
                  files=[dict(path=p.relative_to(PACK).as_posix(), bytes=p.stat().st_size, sha256=sha(p)) for p in files])
    (OUT / 'release-validation.json').write_text(json.dumps(report, indent=2) + '\n')
    (ROOT / 'docs/README_100_BETA.txt').write_text(readme)
    print(json.dumps({k: report[k] for k in ['version', 'status', 'archive', 'package_files']}, indent=2))


if __name__ == '__main__':
    main()
