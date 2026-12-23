"""Package the checked combined 0.9.8 main download. No installation/upload."""
from pathlib import Path
import datetime,hashlib,json,re,shutil,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release098';PACK=OUT/'Wardale 5AT'
PREVIOUS=ROOT/'build_out/test098_original_audio/Wardale 5AT'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
audit=json.loads((OUT/'finish-preservation.json').read_text())
assert audit['failures']==0 and audit['candidate_sha256']==sha(PACK/'ccl_bundle')
assert 'TOTAL 1891 checks; 0 failures' in (OUT/'validation.txt').read_text()
assert 'warnings: 0' in (OUT/'build_report.txt').read_text()
assert 'Checks: 33; failures: 0' in (OUT/'checks/moving-buffers098.txt').read_text()
assert 'checks: 5844; failures: 0' in (OUT/'checks/destruction-import-lifecycle.txt').read_text()
assert 'PASS production:' in (OUT/'finish098-production.txt').read_text()
assert (PACK/'Wardale5ATPaints.dll').read_bytes()==(PREVIOUS/'Wardale5ATPaints.dll').read_bytes()
info=json.loads((PACK/'Info.json').read_text())
assert info['Id']=='PROTO5AT' and info['Version']=='0.9.8'
assert info['Requirements']==['DVCustomCarLoader','DVCustomLicenses']

readme=(PREVIOUS/'README.txt').read_text()
readme=readme.replace('WARDALE 5AT 0.9.8 - LOCAL DEVELOPMENT TEST','WARDALE 5AT 0.9.8 - EXPERIMENTAL')
readme=readme.replace('This is an unpackaged gameplay test build, not the final Nexus release.\n','')
readme=readme.replace('CHECK BEFORE RELEASE','TESTING AND FEEDBACK')
readme=readme.replace('No Realistic Firing adapter or final release ZIP has been made.','Realistic Firing compatibility is not included.')
readme=readme.replace('NEW CONTROLS\n','''INSTALLATION
Install this ZIP directly with Unity Mod Manager. Requires Custom Car Loader
and Custom Licenses. Close the game before replacing an older 5AT installation.
Remove the old separate Builtin Paints companion if still installed; the main
download includes both 2K base paints. Keep the included DLL and BuiltinPaints
folder. Separate Kss brakes and external 4K paints remain optional downloads.

MODEL AND BUFFERS
Smoother stack and dome casing joins, restrained close-range paint grain and
material-only finishes for small machinery retain the existing paint layouts.
Front locomotive and rear tender buffers now use native compression/rebound.
The internal drawbar, running gear and coupling positions remain unchanged.

NEW CONTROLS
''')
(PACK/'README.txt').write_text(readme,encoding='utf-8')
changelog='''electric cold start burner with proper fuel and battery use
battery powered draught fans with variable sound
steam atomiser handover from three bar
new pressure responsive exhaust with a sharp steam hiss
brighter single bell hooter with feathering and trills
soft fan and starter burner sounds
smoother stack dome and heater joins
restrained paint and machinery detailing
working buffers on the loco and tender
built in paints remain included in the main download
'''
assert not re.search(r'[^a-z0-9 \n]',changelog)
(PACK/'CHANGELOG.txt').write_text(changelog,encoding='utf-8')
(OUT/'NEXUS_CHANGELOG.txt').write_text(changelog,encoding='utf-8')
for name in ['UNLICENSE','PERMISSIONS.txt']:shutil.copyfile(PREVIOUS/name,PACK/name)
for source,name in [('docs/BURNER_098.md','BURNER_098.md'),('docs/AUDIO_098.md','AUDIO_098.md'),('docs/BUFFERS_098.md','BUFFERS_098.md'),('FEATURES.md','FEATURES.md'),('POWER_AND_PHYSICS.md','POWER_AND_PHYSICS.md'),('HYBRID_ELECTRICS.md','HYBRID_ELECTRICS.md')]:shutil.copyfile(ROOT/source,PACK/name)
files=sorted(p for p in PACK.rglob('*') if p.is_file())
assert len(list(PACK.rglob('Info.json')))==1 and len(list(PACK.rglob('*.dll')))==1
assert len(list((PACK/'BuiltinPaints').rglob('skin.json')))==6
assert len(list((PACK/'BuiltinPaints').rglob('*.png')))==18
assert not any(p.suffix.lower() in {'.zip','.cs','.py','.ps1','.log'} for p in files)
assert not any(part in {'Library','Temp','backups','checks'} for p in files for part in p.relative_to(PACK).parts)
archive=OUT/'Wardale 5AT 0.9.8.zip'
assert not archive.exists(),'Refuse to overwrite an already packaged release'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in files:z.write(p,p.relative_to(OUT).as_posix())
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 assert len(z.namelist())==len(files) and {n.split('/')[0] for n in z.namelist()}=={'Wardale 5AT'}
 for p in files:assert hashlib.sha256(z.read(p.relative_to(OUT).as_posix())).hexdigest()==sha(p)
record=dict(version='0.9.8',timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 status='UMM installable Nexus upload archive verified with live acceptance pending',
 archive_ready=True,game_acceptance_pending=True,uploaded=False,
 authoring_checks=1891,authoring_failures=0,native_motion_checks=33,native_motion_failures=0,
 native_damage_checks=5844,native_damage_failures=0,finish_preservation_checks=audit['checks'],finish_preservation_failures=0,
 bundle_sha256=sha(PACK/'ccl_bundle'),runtime_sha256=sha(PACK/'Wardale5ATPaints.dll'),
 archive=dict(path=str(archive),sha256=sha(archive),bytes=archive.stat().st_size),
 files=[dict(path=p.relative_to(PACK).as_posix(),bytes=p.stat().st_size,sha256=sha(p)) for p in files],
 limitations=['Live cold start and burner handover sound balance rain shunting save reload and streaming await gameplay acceptance',
 'Global CCL mapper unavailable in legacy Editor fixture explicit native handler assignment used before actual CCL buffer processing',
 'Older 40 kmh crew clipping report not reproduced or claimed fixed'])
(OUT/'release-validation.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:record[k] for k in ['version','status','archive','bundle_sha256']},indent=2))
