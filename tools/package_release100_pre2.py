"""Package the cp92 1.0-pre2 test export (labels, starter feedback, compressor valve, MAIN-only fuse).
Never replaces an existing release folder; does not install."""
from pathlib import Path
import datetime, hashlib, json, shutil, zipfile
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'build_out/test100_pre02/Wardale 5AT'
OUT = ROOT / 'build_out/release100_pre2'
PACK = OUT / 'Wardale 5AT'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
assert not OUT.exists(), 'Refuse to overwrite existing release'
report_text = (SOURCE.parent / 'build_report.txt').read_text(encoding='utf-8', errors='replace')
validation = (SOURCE.parent / 'validation.txt').read_text(encoding='utf-8', errors='replace')
# One expected warning: the retired wall-switch compressor mesh no longer uses its UV2 entry.
assert 'warnings: 1' in report_text and 'UV2 map has 262 entries; 261 meshes used' in report_text
assert 'EXCEPTION' not in report_text and '\nFAIL ' not in '\n' + validation
for needle in ['Cab labels: 28 standoff plates', 'Compressor control: steam isolating handwheel', 'starter drop-out clunk', 'Wall switches respaced']:
    assert needle in report_text, needle
frozen = ROOT / 'build_out/release100_pre/Wardale 5AT 1.0-pre.zip'
frozen_sha = sha(frozen)
shutil.copytree(SOURCE, PACK)
for name in ['FEATURES.md', 'POWER_AND_PHYSICS.md', 'HYBRID_ELECTRICS.md', 'BURNER_098.md', 'AUDIO_098.md', 'BUFFERS_098.md']:
    p = PACK / name
    if p.exists(): p.unlink()
shutil.copyfile(ROOT / 'docs/README_100_PRE.txt', PACK / 'README.txt')
shutil.copyfile(ROOT / 'docs/AUDIO_CREDITS_100_PRE.txt', PACK / 'AUDIO_CREDITS.txt')
changes = ('replaced cab labels with solid standoff plates on every control, square to the crew\n'
           'renamed controls: oil feed, blower fans, damper, burner, compressor, dynamo, headlights\n'
           'removed the floating and duplicate labels including boiler water\n'
           'moved the compressor to a steam valve on the top manifold\n'
           'respaced the driver wall switches with one row of labels\n'
           'made main the only switchable fuse\n'
           'louder starter relay, new starter drop-out clunk, louder ignition and blower fans\n'
           'added a blue ignition flash and starter flicker in the fire window\n')
(PACK / 'CHANGELOG.txt').write_text(changes)
(OUT / 'NEXUS_CHANGELOG.txt').write_text(changes)
info = json.loads((PACK / 'Info.json').read_text())
assert info['Id'] == 'PROTO5AT' and info['AssemblyName'] == 'Wardale5ATPaints.dll'
assert info['Requirements'] == ['DVCustomCarLoader', 'DVCustomLicenses']
files = sorted(p for p in PACK.rglob('*') if p.is_file())
assert len(list(PACK.rglob('Info.json'))) == 1 and len(list(PACK.rglob('*.dll'))) == 1
assert len(list((PACK / 'BuiltinPaints').rglob('skin.json'))) == 6
assert not any(p.suffix.lower() in {'.zip', '.cs', '.py', '.ps1', '.log'} for p in files)
archive = OUT / 'Wardale 5AT 1.0-pre2.zip'
with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for p in files: z.write(p, p.relative_to(OUT).as_posix())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None and len(z.namelist()) == len(files)
    assert {n.split('/')[0] for n in z.namelist()} == {'Wardale 5AT'}
    for p in files: assert hashlib.sha256(z.read(p.relative_to(OUT).as_posix())).hexdigest() == sha(p)
assert sha(frozen) == frozen_sha
report = dict(version=info['Version'], label='1.0-pre2 (cp92)', status='UMM test archive verified; live game acceptance pending',
              timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), installed=False, uploaded=False,
              archive=dict(path=str(archive), bytes=archive.stat().st_size, sha256=sha(archive)),
              bundle_sha256=sha(PACK / 'ccl_bundle'), runtime_sha256=sha(PACK / 'Wardale5ATPaints.dll'),
              files=[dict(path=p.relative_to(PACK).as_posix(), bytes=p.stat().st_size, sha256=sha(p)) for p in files])
(OUT / 'release-validation.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({k: report[k] for k in ['label', 'status', 'archive', 'bundle_sha256']}, indent=2))
