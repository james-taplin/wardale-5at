"""Inspect the exported model candidate and frozen texture assets."""
from pathlib import Path
import sys,json,hashlib,collections
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/asset_reader'))
import UnityPy
out=root/(sys.argv[1] if len(sys.argv)>1 else 'build_out/test22_model_polish')
bundle=out/'PROTO 5AT/ccl_bundle'
env=UnityPy.load(str(bundle))
old=UnityPy.load(str(root/'build_out/test21_lights_buzzer/PROTO 5AT/ccl_bundle'))
checks=[]
def check(ok,msg):
    checks.append(dict(passed=bool(ok),check=msg))
    if not ok:print('FAIL',msg)
def named(env,kind):
    result=collections.defaultdict(list)
    for o in env.objects:
        if o.type.name==kind:
            d=o.read();result[getattr(d,'m_Name','')].append(o)
    return result
objects=named(env,'GameObject')
for name in ['Side door rebate -1','Side door rebate 1','Rear door rebate','Roof_hatch_gasket','damper mounting foot','blowdown mounting foot','atomiser valve spindle']:
    check(bool(objects[name]),'Exported fixed model fitting: '+name)
for name in ['Running gear guard -1','Running gear guard 1','mc_boiler','mc_cab_fittings']:
    check(len(objects[name])==2,'Player and item collision exported: '+name)
for o in env.objects:
    if o.type.name=='Transform':
        d=o.read();name=d.m_GameObject.read().m_Name
        if name=='Control sight_hole':check(abs(d.m_LocalPosition.y-2.35)<1e-5,'Raised sight cover hinge exported at 2.35 m')
    if o.type.name=='MonoBehaviour':
        d=o.read()
        try:kind=d.m_Script.read().m_ClassName
        except (AttributeError,KeyError):continue
        if kind=='ConfigurablePortsDefinitionProxy' and d.m_GameObject.read().m_Name=='fiveATLights':
            tree=o.read_typetree();power=next(r for r in tree['Ports'] if r['Port']['ID']=='POWER')
            check(power['Port']['valueType']==0,'Tender lamp power exported as GENERIC to match engine provider')
oldtex,newtex=named(old,'Texture2D'),named(env,'Texture2D')
for name,rows in oldtex.items():
    if not name.startswith('5AT_'):continue
    a=sorted(hashlib.sha256(o.read().image.tobytes()).hexdigest() for o in rows)
    b=sorted(hashlib.sha256(o.read().image.tobytes()).hexdigest() for o in newtex[name])
    check(a==b,'Texture work paused; exact previous pixels retained: '+name)
meshes=named(env,'Mesh')
for part in ['fairing_valance','cab_shell','roof_hatch','cab_fittings','cab_instrument_art','coupling_rod_rear_L','coupling_rod_rear_R','crosshead_piston_L','crosshead_piston_R']:
    check(any(part in name and 'model_polish' in name for name in meshes),'Derived model correction exported: '+part)
result=dict(bundle_sha256=hashlib.sha256(bundle.read_bytes()).hexdigest(),checks=checks,failures=sum(not c['passed'] for c in checks))
(out/'model_polish_export_audit.json').write_text(json.dumps(result,indent=2))
print(len(checks),'model polish export checks;',result['failures'],'failures')
sys.exit(bool(result['failures']))
