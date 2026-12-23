"""Check serialized release data rather than only the authoring code."""
from pathlib import Path
import sys,json,hashlib
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/asset_reader'))
import UnityPy
out=root/(sys.argv[1] if len(sys.argv)>1 else 'build_out/test16_controls_fit')
expected_version=sys.argv[2] if len(sys.argv)>2 else '0.1.15'
env=UnityPy.load(str(out/'PROTO 5AT/ccl_bundle'))
records=[]
for o in env.objects:
    if o.type.name!='MonoBehaviour':continue
    d=o.read()
    try:n=d.m_Script.read().m_ClassName
    except Exception:continue
    records.append((n,o.read_typetree()))
checks=[]
def check(ok,msg):checks.append(dict(passed=bool(ok),check=msg))
screws=[d for n,d in records if n=='Screw']
check(len(screws)==6,'Six working handwheel specs exported; lubricator is a toggle')
for i,d in enumerate(screws):
    check(not d['ZeroCenterOfMass'],f'Handwheel {i}: safe CCL initialization setting')
    check(d['Revolutions']>0 and bool(d['colliderGameObjects']),f'Handwheel {i}: positive travel and interaction collider')
attachments=[d for n,d in records if n=='CoupledAttachment']
check(len(attachments)==5,'Two drawbar ends, one fall plate, and two moving floor collider attachments')
for d in attachments:
    check(d['MovedObject']['m_PathID']!=0 and d['ConnectionTag'] in ['5AT_DRAWBAR_ENGINE','5AT_DRAWBAR_TENDER','5AT_GANGWAY_ENGINE'] and d['Mode']==0,'Valid native rigid attachment target')
tags=[d['Tag'] for n,d in records if n=='CoupledAttachmentTag']
check(sorted(tags)==['5AT_DRAWBAR_ENGINE','5AT_DRAWBAR_TENDER','5AT_GANGWAY_ENGINE'],'Unique mating anchors exported')
check(not any(n=='MultipleUnitGenericControl' for n,d in records),'No new MU feature')
info=json.loads((out/'PROTO 5AT/Info.json').read_text(encoding='utf-8-sig'))
check(info['Version']==expected_version and info['Requirements']==['DVCustomCarLoader'],'Release version and sole CCL dependency')
result=dict(bundle_sha256=hashlib.sha256((out/'PROTO 5AT/ccl_bundle').read_bytes()).hexdigest(),checks=checks,failures=sum(not c['passed'] for c in checks))
(out/'controls_fit_export_audit.json').write_text(json.dumps(result,indent=2))
print(f"Controls/fit export audit: {len(checks)} checks, {result['failures']} failures")
for c in checks:
    if not c['passed']:print('FAIL',c['check'])
sys.exit(bool(result['failures']))
