"""Final artifact checks for the targeted 0.9.7 cubby repair."""
from pathlib import Path
import hashlib,json,re,struct,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release097_cubby';PACK=OUT/'Wardale 5AT'
archive=OUT/'Wardale 5AT 0.9.7.zip';receipt=json.loads((OUT/'package-validation.json').read_text(encoding='utf-8-sig'))
checks=[]
def check(ok,label):checks.append(dict(passed=bool(ok),check=label))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
check(sha(archive)==receipt['sha256'],'ZIP matches packaging SHA256')
check(sha(PACK/'ccl_bundle')==receipt['bundle_sha256'],'bundle matches packaging SHA256')
with zipfile.ZipFile(archive) as z:
    files=[i for i in z.infolist() if not i.is_dir()]
    check(z.testzip() is None,'archive CRC integrity')
    check(len(files)==35 and len({i.filename for i in files})==35,'35 unique files')
    check(all(not Path(i.filename).is_absolute() and '..' not in Path(i.filename).parts and Path(i.filename).parts[0]=='Wardale 5AT' for i in files),'one mod root; no traversal paths')
    check(not any(i.filename.lower().endswith('.zip') for i in files),'no nested ZIPs')
    check(all(z.read(i)==(OUT/i.filename).read_bytes() for i in files),'every archived file matches built/package source')
    check(sum(i.filename.endswith('/Info.json') for i in files)==1,'one UMM mod identity')
    info=json.loads(z.read('Wardale 5AT/Info.json'))
    check(info['Id']=='PROTO5AT' and info['Version']=='0.9.7','canonical identity; version remains 0.9.7')
    check(info['Requirements']==['DVCustomCarLoader','DVCustomLicenses'],'no new mandatory dependencies')
    check(info['AssemblyName']=='Wardale5ATPaints.dll' and info['EntryMethod']=='Wardale5AT.Paints.Load','existing integrated-paint loader retained')
    pngs=[i for i in files if i.filename.endswith('.png')]
    check(len(pngs)==18 and all(struct.unpack('>II',z.read(i)[16:24])==(2048,2048) for i in pngs),'eighteen built-in 2K PNGs retained')
    skins=[json.loads(z.read(i)) for i in files if i.filename.endswith('/skin.json')]
    check(len(skins)==6 and {s['CarId'] for s in skins}=={'PROTO5AT','PROTO5AT_tender'},'six paint definitions for two canonical vehicles')
    check(all(s['Name'] in ('DVRT','DVRT_New','Null') for s in skins),'paint identities unchanged')
    check('TENDER CUBBY GADGET PLACEMENT' in z.read('Wardale 5AT/README.txt').decode(),'player instructions describe cubby repair')
    check(all(any(i.filename.endswith('/'+name) for i in files) for name in ('UNLICENSE','PERMISSIONS.txt')),'license and permissions included')
build=(OUT/'build_report.txt').read_text();fixture=(ROOT/'build_out/cp75_cubby_review/checks.txt').read_text()
audit=json.loads((OUT/'preservation-audit.json').read_text())
check('validation: 1875 checks; 0 failures' in build and 'EXCEPTION' not in build and 'warnings: 0' in build,'build and native export gates pass')
check('failures: 0' in fixture and not re.search(r'^FAIL ',fixture,re.M),'targeted mounting/access checks pass')
check('Bundle SHA256: '+sha(PACK/'ccl_bundle') in fixture,'fixture identifies this exact exported bundle')
check(audit['failures']==0 and audit['candidate_sha256']==sha(PACK/'ccl_bundle'),'preservation audit matches this exact bundle')
report=dict(version='0.9.7',checks=len(checks),failures=sum(not c['passed'] for c in checks),results=checks,
    artifact_ready=all(c['passed'] for c in checks),full_gameplay_validated=False,
    remaining=['Live physical gadget placement/fastening/wiring/power and save/reload/streaming remain unverified.','The separate reported 40+ km/h crew clipping is not claimed fixed.'],
    existing_editor_warnings='Two unchanged CS0252 warnings in Proto5ATControlSounds.cs; no new compile errors or build-tool warnings.')
(OUT/'release-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ('version','checks','failures','artifact_ready','full_gameplay_validated','remaining')},indent=2))
raise SystemExit(bool(report['failures']))
