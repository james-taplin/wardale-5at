from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/test28_water_glass'
GAME=Path('B:/SteamLibrary/steamapps/common/Derail Valley')
log=Path('C:/Users/USER/AppData/LocalLow/Altfuture/Derail Valley/Player.log').read_bytes()
t=log.decode('utf-8',errors='replace')
start=t.index("[PROTO5AT] Version '0.1.27'. Loading.")
for name in ('PROTO5AT','PROTO5AT_tender'): assert f'Successfully loaded car type {name}' in t[start:]
manifest=json.loads((OUT/'release_manifest.json').read_text(encoding='utf-8-sig'))
for row in manifest['files']:
    p=GAME/'Mods'/row['target']
    assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],str(p)
(OUT/'Player-load-passed.log').write_bytes(log)
p=OUT/'installation_receipt.json';r=json.loads(p.read_text(encoding='utf-8-sig'))
r['ccl_load_validation']='PASS: 0.1.27 engine and tender successfully loaded; full gameplay acceptance pending'
r['load_evidence']='Player-load-passed.log'
p.write_text(json.dumps(r,indent=2))
p=ROOT/'HANDOFF.md';t=p.read_text(encoding='utf-8-sig')
t=t.replace('- Current 0.1.27 load status: check `build_out/test28_water_glass/installation_receipt.json`.','- Current 0.1.27 actual game startup passed for both cars. Evidence:\n  `build_out/test28_water_glass/Player-load-passed.log`; 29 installed hashes verified.')
p.write_text(t,encoding='utf-8')
p=ROOT/'docs/5AT_LOCOMOTIVE_REPORT.md';t=p.read_text(encoding='utf-8-sig')
t=t.replace('The prior 0.1.26 release successfully loaded engine and tender in the actual game after fixing deleted particle references. That earlier startup is not proof of every 0.1.27 gameplay feature. Use the latest installation receipt/load evidence for current deployment status.','0.1.27 is installed, all 29 model/skin hashes verified, and both engine and tender successfully loaded in the actual game. Evidence: build_out/test28_water_glass/installation_receipt.json and Player-load-passed.log. Startup success is not proof of every gameplay feature. Saves were not edited; the prior 0.1.26 files were backed up.')
p.write_text(t,encoding='utf-8')
p=ROOT/'docs/CLAUDE_REVIEW_REQUEST.md';t=p.read_text(encoding='utf-8-sig');identity=json.loads((OUT/'review_identity.json').read_text(encoding='utf-8-sig'))
t=t.replace('The exact review identity will also be recorded in review_identity.json.','Confirmed installed bundle SHA256: '+identity['sha256']+'. Both cars passed actual game startup; full gameplay acceptance remains pending. Identity is recorded in review_identity.json.')
p.write_text(t,encoding='utf-8')
checks=[]
for directory,project in [('Editor','Editor'),('Shaders','Shaders')]:
    for p in (ROOT/'unity_src'/directory).glob('*'):
        if p.suffix not in ('.cs','.shader'): continue
        assert p.read_bytes()==(ROOT/'PROTO 5AT/Assets/5AT'/project/p.name).read_bytes()
        checks.append(str(p.relative_to(ROOT)))
for filename in ('5AT_LOCOMOTIVE_REPORT.md','5AT_OPERATING_GUIDE.md','CLAUDE_REVIEW_REQUEST.md'):
    p=ROOT/'docs'/filename;assert p.stat().st_size>2000
    checks.append(str(p.relative_to(ROOT)))
(ROOT/'reference/cp38_source_docs_audit.json').write_text(json.dumps({'source_project_matches':checks,'installed_hashes_verified':29,'model_version':'0.1.27','ccl_load':'PASS','full_gameplay':'Pending','failures':0},indent=2))
print('0.1.27 actual CCL load passed for both cars; 29 installed hashes verified; source/docs audit passed.')
