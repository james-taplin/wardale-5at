"""Repackage the access candidate as 0.9.6 after the user's version decision.

Run only after Build.ps1 -OutputName release096_access_safety. No installation.
Compare every exported object class against the tested 0.9.7 candidate, allowing
only CustomCarPack.Version and existing generated damage-mesh GUID labels.
"""
from pathlib import Path
import collections, datetime, hashlib, json, re, shutil, sys, zipfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release096_access_safety'
PACK=OUT/'Wardale 5AT'
PREVIOUS=ROOT/'build_out/release097_access_safety'
OLDPACK=PREVIOUS/'Wardale 5AT'
PAINTS=ROOT/'build_out/release096_skin_damage/Wardale 5AT Builtin Paints 0.9.6.zip'
filesha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

# Reuse the established semantic PPtr/geometry normalizer, without executing
# the historical skin-specific assertions following its helper definitions.
sys.argv=[sys.argv[0],str(OLDPACK/'ccl_bundle'),str(PACK/'ccl_bundle'),
          '--out',str(OUT/'checks/renumber-preservation.json')]
helpers=(ROOT/'tools/audit_builtin094.py').read_text()
exec(compile(helpers[:helpers.index('b=Bundle(a.baseline)')], 'audit_bundle_helpers', 'exec'))
old,new=Bundle(a.baseline),Bundle(a.candidate)
results=[]
def record(ok,label,**details):
    results.append(dict(passed=bool(ok),check=label,**details))

for kind in sorted({o.type.name for o in old.env.objects}|{o.type.name for o in new.env.objects}):
    # The bundle's container contains generated preload offsets and file-index
    # bookkeeping. Compare its asset keys/semantic targets separately below.
    if kind=='AssetBundle':
        continue
    x,y=old.inventory(kind),new.inventory(kind)
    record(x==y,kind+' complete normalized contents preserved',
           baseline_count=sum(x.values()),candidate_count=sum(y.values()),
           removed=sum((x-y).values()),added=sum((y-x).values()))

def container(b):
    return collections.Counter((key,b.identity(ptr.path_id)) for key,ptr in b.env.container.items())
record(container(old)==container(new),'bundle asset keys and semantic targets preserved')
def versions(b):
    return [b.tree(o.path_id).get('Version') for o in b.env.objects
            if o.type.name=='MonoBehaviour' and
            b.tree(b.tree(o.path_id)['m_Script']['m_PathID'])['m_ClassName']=='CustomCarPack']
record(versions(old)==['0.9.7'] and versions(new)==['0.9.6'],
       'only requested CCL pack version transition',baseline=versions(old),candidate=versions(new))
info=json.loads((PACK/'Info.json').read_text(encoding='utf-8-sig'))
record(info['Id']=='PROTO5AT' and info['Version']=='0.9.6', 'canonical identity and UMM version 0.9.6')
record(info['Requirements']==['DVCustomCarLoader','DVCustomLicenses'] and 'EntryMethod' not in info,
       'dependencies and no-entrypoint contract unchanged')
oldchecks=json.loads((PREVIOUS/'checks/preservation.json').read_text())
record(oldchecks['failures']==0 and oldchecks['candidate_sha256']==filesha(OLDPACK/'ccl_bundle'),
       'compared baseline is the access candidate that passed the 78-check audit')
record('TOTAL 1871 checks; 0 failures' in (OUT/'validation.txt').read_text(), 'rebuild validation 1871/0')
record('warnings: 0' in (OUT/'build_report.txt').read_text(), 'rebuild reports zero warnings')
fixture=ROOT/'reference/cp67_access_safety/final_native_contract/checks.txt'
record('Checks: 89; failures: 0.' in fixture.read_text(), 'prior native access fixture 89/0 retained')
for f in (PREVIOUS/'Wardale 5AT Builtin Paints').rglob('*'):
    if f.is_file() and f.suffix in {'.json','.png'} and f.name!='Info.json':
        record(f.read_bytes()==(OUT/'Wardale 5AT Builtin Paints'/f.relative_to(PREVIOUS/'Wardale 5AT Builtin Paints')).read_bytes(),
               'generated paint data unchanged: '+f.parent.name+'/'+f.name)
report=dict(request='Renumber the tested 0.9.7 access candidate to 0.9.6',
    baseline=str(OLDPACK/'ccl_bundle'),candidate=str(PACK/'ccl_bundle'),
    baseline_sha256=filesha(OLDPACK/'ccl_bundle'),candidate_sha256=filesha(PACK/'ccl_bundle'),
    normalization='Generated damage_mesh GUID labels normalized; full geometry and references compared. Only CustomCarPack.Version excluded from object inventories and verified separately.',
    checks=len(results),failures=sum(not r['passed'] for r in results),results=results)
(OUT/'checks').mkdir(exist_ok=True)
(OUT/'checks/renumber-preservation.json').write_text(json.dumps(report,indent=2)+'\n')
if report['failures']:
    print(json.dumps([r for r in results if not r['passed']],indent=2))
    raise SystemExit('Renumber preservation failed; no ZIP produced.')

for name in ['README.txt','UNLICENSE','PERMISSIONS.txt']:
    text=(OLDPACK/name).read_text().replace('0.9.7','0.9.6')
    if name=='README.txt':
        text=text.replace('It is not needed for this appearance update.', 'It remains optional for this locomotive.')
    (PACK/name).write_text(text,encoding='utf-8')

changelog=(OLDPACK/'CHANGELOG.txt').read_text()
access,skin=changelog.split('WARDALE 5AT 0.9.6\n',1)
access=access.replace('WARDALE 5AT 0.9.7 - NATIVE ACCESS CORRECTIONS',
                      'WARDALE 5AT 0.9.6 - SKIN, DAMAGE AND ACCESS CORRECTIONS')
access=access.replace('existing 0.9.6 corrections','skin and damage corrections below')
(PACK/'CHANGELOG.txt').write_text(access+'SKIN AND DAMAGE CORRECTIONS\n'+skin,encoding='utf-8')
for name in ['FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:
    p=PACK/name
    if p.exists():p.unlink()
info['HomePage']='https://www.nexusmods.com/derailvalley/mods/1770'
(PACK/'Info.json').write_text(json.dumps(info,indent=2)+'\n')
assert not list(PACK.rglob('*.dll')) and not list(PACK.rglob('skin.json'))
files=sorted(p for p in PACK.rglob('*') if p.is_file())
assert not any(p.suffix.lower()=='.zip' for p in files)
archive=OUT/'Wardale 5AT 0.9.6.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for f in files:z.write(f,f.relative_to(OUT).as_posix())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert {n.split('/')[0] for n in z.namelist()}=={'Wardale 5AT'}
    for f in files:
        assert hashlib.sha256(z.read(f.relative_to(OUT).as_posix())).hexdigest()==filesha(f)
    for name in ['README.txt','CHANGELOG.txt','Info.json']:
        assert '0.9.7' not in z.read('Wardale 5AT/'+name).decode('utf-8')
assert filesha(PAINTS)=='bc6f88fde1928731f7e1826da718d026b6ff5b13ffaf84439d62c66d0abd7531'
record_data=dict(version='0.9.6',timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    status='renumbered access candidate; not installed/uploaded; live acceptance pending',
    release_ready=False,game_acceptance_pending=True,
    build_checks=1871,build_failures=0,build_warnings=0,
    renumber_preservation=dict(path=str(OUT/'checks/renumber-preservation.json'),checks=report['checks'],failures=0),
    previous_access_fixture=dict(path=str(fixture),checks=89,failures=0,
        carried_forward='All serialized runtime content is semantically identical except pack version; no repeated gameplay tests claimed.'),
    unchanged_companion=dict(path=str(PAINTS),sha256=filesha(PAINTS)),
    archive=dict(path=str(archive),bytes=archive.stat().st_size,sha256=filesha(archive),
        bundle_sha256=filesha(PACK/'ccl_bundle'),files=[dict(path=f.relative_to(PACK).as_posix(),sha256=filesha(f)) for f in files]),
    limitations=['Moving-cab, actual six-cup refill, VR hardware, streaming and saves still need game acceptance.',
                 'Skin Manager destruction/reload theme overwrite remains external and unresolved here.',
                 'Rear oil cups can be occluded by real cab floor at some crank positions.'])
(OUT/'release-validation.json').write_text(json.dumps(record_data,indent=2)+'\n')
print(json.dumps({k:record_data[k] for k in ['version','renumber_preservation','archive']},indent=2))
