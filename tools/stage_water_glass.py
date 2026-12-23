"""Seal checkpoint 38, preserving earlier releases and installation evidence."""
from pathlib import Path
import collections, hashlib, json, shutil, sys
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/test28_water_glass'
OLD=ROOT/'build_out/test27_particle_loadfix'
sys.path.insert(0,str(ROOT/'tools/asset_reader'))
import UnityPy
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
checks=[]
def check(ok, message):
    checks.append({'passed':bool(ok),'check':message})
    if not ok: raise AssertionError(message)
def inventory(env,kind):
    groups=collections.defaultdict(list)
    for o in env.objects:
        if o.type.name!=kind: continue
        d=o.read_typetree()
        data=o.read().image.tobytes() if kind=='Texture2D' else json.dumps({k:d.get(k) for k in ('m_VertexData','m_IndexBuffer','m_SubMeshes')},sort_keys=True,default=lambda x:list(x)).encode()
        groups[d['m_Name']].append(hashlib.sha256(data).hexdigest())
    return {k:sorted(v) for k,v in groups.items()}
a=UnityPy.load(str(OLD/'PROTO 5AT/ccl_bundle'))
b=UnityPy.load(str(OUT/'PROTO 5AT/ccl_bundle'))
for kind in ('Mesh','Texture2D'): check(inventory(a,kind)==inventory(b,kind),kind+' data/inventory unchanged')
glasses=0
for o in b.objects:
    if o.type.name!='MonoBehaviour': continue
    try: name=o.read().m_Script.read().m_ClassName
    except Exception: continue
    d=o.read_typetree()
    if name=='IndicatorScalerProxy' and abs(d.get('minValue',0)-.62)<1e-5:
        check(abs(d['maxValue']-.96)<1e-5,'Exported working glass upper bound .96'); glasses+=1
    if name=='ParticlesPortReadersControllerProxy':
        for refs,payload in (('_goPort','_ports'),('_goColorPort','_colorPorts')):
            check(len(d[refs])==len(d[payload]),refs+' payload count matches')
            for link in d[refs]: check(link['m_PathID']!=0 and link['m_PathID'] in o.assets_file.objects,'Particle reference resolves')
check(glasses==2,'Two exported sight glasses calibrated .62..96')
check('TOTAL 1329 checks; 0 failures' in (OUT/'validation.txt').read_text(),'Build 1329/0')
for folder,count in [('cp38_water_glass',70),('cp38_fireman_water',670)]:
    t=(ROOT/'build_out'/folder/'checks.txt').read_text()
    check(f'Checks: {count}; exit code: 0' in t and 'FAIL ' not in t,folder+' native checks pass')
archive=ROOT/'reference/handover_archive/checkpoint38_before_water_glass'
archive.mkdir(parents=True,exist_ok=True)
for filename in ('README.txt','FEATURES.md','HANDOFF.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','PROGRESS.md'):
    p=ROOT/filename
    if not (archive/filename).exists(): shutil.copy2(p,archive/filename)
    t=(archive/filename).read_text(encoding='utf-8-sig')
    # Preserve historical body; add a current status overriding checkpoint 37.
    header='Checkpoint 38 — 10 October 2026. Model 0.1.27, skins 1.0.1.\nCandidate: build_out/test28_water_glass. Deployment status is recorded in its installation_receipt.json.\nWater glasses/F4 now span .62..96; crown .60 and outlet .98 unchanged.\nBuild 1329/0; native firing/display 70/0; lights/Fireman curves 670/0.\nThe Fireman water-threshold bug is corrected; oil-firing assistance remains incompatible.\nFull reports: docs/5AT_LOCOMOTIVE_REPORT.md, docs/5AT_OPERATING_GUIDE.md, docs/CLAUDE_REVIEW_REQUEST.md.\nPrior CCL game-load proof applies to 0.1.26; latest load evidence must be checked separately.\n\n'
    if filename=='HANDOFF.md':
        header='# PROTO 5AT current handover\n\n'+header+'Latest source/project copies synchronized. Use tools/InstallWaterGlass.ps1 only for this sealed release.\nEarlier release evidence follows; its version and path are historical.\n\n'
    t=t.replace('Fireman Assistant fork is not oil-aware and has incompatible water thresholds;\nmanual oil firing/feedwater operation remains necessary.', 'Fireman Assistant fork is not oil-aware. Checkpoint 38 fixes its water thresholds;\nmanual oil firing and monitored water operation remain necessary during acceptance.')
    t=t.replace("oil feed/atomiser/shutoff, and uses unsuitable water thresholds from the glass's\n0..1 display limits. Keep it dismissed for this locomotive until a separate\nintegration corrects oil firing and water-range selection.","oil feed/atomiser/shutoff. Checkpoint 38 corrects the glass water thresholds.\nDo not treat the assistant as oil-aware; evaluate water assistance separately.")
    p.write_text(header+t,encoding='utf-8')
for filename in ('README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md'): shutil.copy2(ROOT/filename,OUT/'PROTO 5AT'/filename)
manifest=json.loads((OLD/'release_manifest.json').read_text())
files=[]
for row in manifest['files']:
    source=row['source'].replace('test27_particle_loadfix','test28_water_glass')
    p=ROOT/source
    if '5AT_Exterior_Liveries' in source: check(sha(p)==row['sha256'],'Skin file unchanged '+p.name)
    files.append({'source':source,'target':row['target'],'sha256':sha(p)})
(OUT/'release_manifest.json').write_text(json.dumps({'model_version':'0.1.27','skin_version':'1.0.1','files':files,'game_acceptance':'Pending'},indent=2))
s=(ROOT/'tools/InstallParticleLoadfix.ps1').read_text().replace('test27_particle_loadfix','test28_water_glass').replace('0.1.26','0.1.27').replace('0.1.25','0.1.26')
(ROOT/'tools/InstallWaterGlass.ps1').write_text(s)
identity={'version':'0.1.27','bundle':str(OUT/'PROTO 5AT/ccl_bundle'),'sha256':sha(OUT/'PROTO 5AT/ccl_bundle'),'checks':checks,'game_acceptance':'Pending'}
(OUT/'review_identity.json').write_text(json.dumps(identity,indent=2))
for p in (ROOT/'unity_src/Editor').glob('*.cs'): check(sha(p)==sha(ROOT/'PROTO 5AT/Assets/5AT/Editor'/p.name),'Source/project match '+p.name)
(OUT/'water_glass_audit.json').write_text(json.dumps({'checks':checks,'failures':0},indent=2))
print(len(checks),'audit checks pass; sealed',len(files),'files; bundle',identity['sha256'])
