"""Check preserved export assets and seal checkpoint 34."""
from pathlib import Path
import sys,json,hashlib,collections
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/asset_reader'))
import UnityPy
OUT=ROOT/'build_out/test24_gameplay_polish'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def assets(env,kind):
    r=collections.defaultdict(list)
    for o in env.objects:
        if o.type.name==kind:r[o.read_typetree()['m_Name']].append(o)
    return r
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,default=lambda x:list(x)).encode()).hexdigest()
old=UnityPy.load(str(ROOT/'build_out/test23_cab_materials/PROTO 5AT/ccl_bundle'))
new=UnityPy.load(str(OUT/'PROTO 5AT/ccl_bundle'))
checks=[]
def check(ok,label):
    checks.append(dict(passed=bool(ok),check=label))
    if not ok:print('FAIL',label)
a,b=assets(old,'Mesh'),assets(new,'Mesh')
removed={'cab_fittings_extra','ctl_sight_hole','ctl_sight_hole_LOD1','fire_window_flame','fire_window_glass','fire_window_ring'}
changed={'cab_instrument_art_model_polish','cab_fittings_LOD1_model_polish','cab_fittings_LOD2_model_polish','cab_fittings_model_polish'}
check(set(a)-set(b)==removed,'Only obsolete viewing hardware and replaced ignition housing meshes removed')
check(set(b)-set(a)=={'cab_fittings_extra_model_polish'},'Only relocated ignition housing mesh added')
fields=('m_SubMeshes','m_VertexData','m_IndexBuffer','m_IndexFormat','m_LocalAABB','m_BindPose','m_CompressedMesh','m_Shapes')
for name in set(a)&set(b)-changed:
    sig=lambda group:sorted(digest({k:o.read_typetree().get(k) for k in fields}) for o in group)
    check(sig(a[name])==sig(b[name]),'Unrelated mesh geometry/UVs unchanged: '+name)
a,b=assets(old,'Texture2D'),assets(new,'Texture2D')
check(set(a)==set(b),'Material revision texture inventory preserved')
for name in a:
    sig=lambda group:sorted(hashlib.sha256(o.read().image.tobytes()).hexdigest() for o in group)
    check(sig(a[name])==sig(b.get(name,[])),'Texture pixels preserved: '+name)
info=json.loads((OUT/'PROTO 5AT/Info.json').read_text(encoding='utf-8-sig'))
check(info['Version']=='0.1.23' and info['Requirements']==['DVCustomCarLoader'],'0.1.23 retains CCL-only dependency')
check('TOTAL 1298 checks; 0 failures' in (OUT/'validation.txt').read_text(),'Build 1298/0')
for path,marker in [('cp34_gameplay_final/checks.txt','Checks: 59; exit code: 0'),('cp34_model_polish/inspection.txt','Final model polish checks: 120; exit code: 0'),('cp34_lights/checks.txt','Checks: 654; exit code: 0')]:
    check(marker in (ROOT/'build_out'/path).read_text(),'Native validation: '+path)
report=dict(checks=checks,failures=sum(not c['passed'] for c in checks),bundle_sha256=sha(OUT/'PROTO 5AT/ccl_bundle'),game_acceptance='Pending: actual crash effects, audio listening and controls in game')
(OUT/'gameplay_export_audit.json').write_text(json.dumps(report,indent=2))
print(len(checks),'checks;',report['failures'],'failures')
sys.exit(bool(report['failures']))
