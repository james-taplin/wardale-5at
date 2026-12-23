"""Package the validated 1.0-pre export for UMM; never replace a frozen archive."""
from pathlib import Path
import datetime,hashlib,json,shutil,zipfile
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'build_out/test100_pre01/Wardale 5AT'
OUT=ROOT/'build_out/release100_pre'
PACK=OUT/'Wardale 5AT'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert not OUT.exists(),'Refuse to overwrite existing release'
validation=json.loads((SOURCE.parent/'export-audit.json').read_text())
assert validation['failures']==0 and validation['candidate_sha256']==sha(SOURCE/'ccl_bundle')
assert 'warnings: 0' in (SOURCE.parent/'build_report.txt').read_text()
assert '0 failures' in (SOURCE.parent/'validation.txt').read_text()
for relative,needle in [
 ('audio-checks/original-audio098-checks.txt','failures: 0'),
 ('service-checks/source-clone-checks.txt','failures: 0'),
 ('label-checks/burner098-visual-checks.txt','failures: 0'),
]:
    assert needle in (SOURCE.parent/relative).read_text(),relative
frozen=ROOT/'build_out/release099/Wardale 5AT 0.9.9.zip'
assert sha(frozen)=='dc0dc72d10fc1051ea28c679bc31e71dd63e929fb3c1b8639901396dcadf4b15'
shutil.copytree(SOURCE,PACK)
# Ship one current player guide instead of contradictory older operating/audio
# writeups. Technical authoring evidence remains beside the ZIP, not inside it.
for name in ['FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','BURNER_098.md','AUDIO_098.md','BUFFERS_098.md']:
    p=PACK/name
    if p.exists():p.unlink()
shutil.copyfile(ROOT/'docs/README_100_PRE.txt',PACK/'README.txt')
shutil.copyfile(ROOT/'docs/AUDIO_CREDITS_100_PRE.txt',PACK/'AUDIO_CREDITS.txt')
changes=('fixed native service bay detection for loco and tender\n'
 'added the tender water crane filling target\n'
 'checked diesel and battery native service sockets\n'
 'renamed injector burner and atomiser controls\n'
 'added missing cab labels and water and fuel identifiers\n'
 'added startup acceptance relay and ignition ticks\n'
 'reworked hooter into a single coherent note\n'
 'revoiced chuffs with recorded releases sharper hiss and smoother running beds\n')
(PACK/'CHANGELOG.txt').write_text(changes)
(OUT/'NEXUS_CHANGELOG.txt').write_text(changes)
info=json.loads((PACK/'Info.json').read_text())
assert info['Version']=='1.0-pre' and info['Id']=='PROTO5AT'
assert info['AssemblyName']=='Wardale5ATPaints.dll'
assert info['Requirements']==['DVCustomCarLoader','DVCustomLicenses']
files=sorted(p for p in PACK.rglob('*') if p.is_file())
assert len(list(PACK.rglob('Info.json')))==1 and len(list(PACK.rglob('*.dll')))==1
assert len(list((PACK/'BuiltinPaints').rglob('skin.json')))==6
assert len(list((PACK/'BuiltinPaints').rglob('*.png')))==18
assert not any(p.suffix.lower() in {'.zip','.cs','.py','.ps1','.log'} for p in files)
assert not any(part in {'Library','Temp','backups','checks','5ATCabProbe'} for p in files for part in p.relative_to(PACK).parts)
archive=OUT/'Wardale 5AT 1.0-pre.zip'
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in files:z.write(p,p.relative_to(OUT).as_posix())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert len(z.namelist())==len(files)
    assert {n.split('/')[0] for n in z.namelist()}=={'Wardale 5AT'}
    for p in files:assert hashlib.sha256(z.read(p.relative_to(OUT).as_posix())).hexdigest()==sha(p)
assert sha(frozen)=='dc0dc72d10fc1051ea28c679bc31e71dd63e929fb3c1b8639901396dcadf4b15'
report=dict(version='1.0-pre',status='UMM test archive verified; live game acceptance pending',
 timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),installed=False,uploaded=False,
 archive=dict(path=str(archive),bytes=archive.stat().st_size,sha256=sha(archive)),
 bundle_sha256=sha(PACK/'ccl_bundle'),runtime_sha256=sha(PACK/'Wardale5ATPaints.dll'),
 exported_asset_checks=validation['checks'],exported_asset_failures=validation['failures'],
 old099_zip_unchanged=True,files=[dict(path=p.relative_to(PACK).as_posix(),bytes=p.stat().st_size,sha256=sha(p)) for p in files],
 limitations=['No live servicing transactions or gameplay acceptance claimed','Audio quality requires in-game listening; chuff donor is a public HQ MP3 preview, not lossless field source','No Realistic Firing adapter included'])
(OUT/'release-validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['version','status','archive','bundle_sha256']},indent=2))
