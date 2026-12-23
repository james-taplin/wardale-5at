"""Check the actual exported optic setups and latching buzzer, not only source."""
from pathlib import Path
import hashlib, json, sys
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools/asset_reader'))
import UnityPy
out = root / (sys.argv[1] if len(sys.argv) > 1 else 'build_out/test21_lights_buzzer')
expected_version = sys.argv[2] if len(sys.argv)>2 else '0.1.20'
bundle = out / 'PROTO 5AT/ccl_bundle'
env = UnityPy.load(str(bundle))
rows = []
for obj in env.objects:
    if obj.type.name != 'MonoBehaviour': continue
    try:
        data = obj.read()
        name = data.m_GameObject.read().m_Name if data.m_GameObject.m_PathID else None
        rows.append((data.m_Script.read().m_ClassName, name, obj.read_typetree(), obj))
    except (AttributeError, KeyError): pass
checks = []
def check(ok, msg): checks.append(dict(passed=bool(ok), check=msg))
def get(kind, name=None): return [(d,o) for k,n,d,o in rows if k==kind and (name is None or n==name)]
def linked(obj, ref): return obj.assets_file.objects[ref['m_PathID']]
for main,obj in get('HeadlightsMainControllerProxy'):
    front, rear = main['headlightSetupsFront'], main['headlightSetupsRear']
    active = front if len(front)==5 else rear
    check(sorted((len(front),len(rear)))==[1,5], 'Each vehicle has five active-end setups and one unused-end OFF setup')
    for i,ref in enumerate(active):
        setup = linked(obj,ref).read_typetree()
        check(setup['setting']==[0,2,2,2,3][i] and setup['mainOffSetup']==(i==0), f'Optic setup index {i} selects supported native Standard behaviour')
        controllers = setup['subControllers']
        if i==0:
            check(not controllers, 'OFF setup has no active optic controller')
            continue
        check(len(controllers)==1, f'Setup {i} selects exactly one optic group')
        sub_obj = linked(obj,controllers[0])
        sub = sub_obj.read_typetree()
        group = sub_obj.read().m_GameObject.read().m_Name
        check(group==['','Red','Markers','Dipped','Full'][i], f'Setup {i} points to {group}')
        check(bool(sub['headlights']), f'{group} has real lamp optics')
        check(bool(sub['lightSources'])==(i>=3), f'{group}: road lights only for dipped/full')
        for ref in sub['headlights']:
            head_obj = linked(sub_obj,ref)
            head = head_obj.read_typetree()
            check(bool(head['glare']['m_PathID']) and bool(head['headlightRenderer']['m_PathID']), f'{group} optic/glare and emission renderer are assigned')
            mat = linked(head_obj,head['emissionMaterialLit']).read().m_Name
            check(mat==('lens_red' if i==1 else 'lens_white'), f'{group} has the expected emission colour')
            check(bool(head['_beam']['m_PathID'])==(i>=3 and '_head_' in head_obj.read().m_GameObject.read().m_Name), f'{group}: beam exists only on road-headlamp optics')
            if head['_beam']['m_PathID']:
                check(abs(head['_intensityOutsideMax']-(.04 if i==4 else .01))<1e-7, f'{group} has the expected native beam intensity')
toggle, _ = get('ToggleSwitchProxy','Control warning_buzzer')[0]
check(not get('LeverProxy','Control warning_buzzer') and not get('Screw','Control warning_buzzer'), 'Buzzer has no spring-return or wheel-axis component')
check(toggle['jointLimitMin']!=toggle['jointLimitMax'], 'Buzzer toggle retains authored physical travel')
check(len(get('ToggleSwitchUseKeyboardInputProxy','Control warning_buzzer'))==1, 'Buzzer keyboard uses native toggle action')
feed,_ = get('InteractablePortFeederProxy','Control warning_buzzer')[0]
check(feed['portId']=='bellControl.EXT_IN', 'Buzzer toggle drives its existing electric control')
info=json.loads((out/'PROTO 5AT/Info.json').read_text(encoding='utf-8-sig'))
check(info['Version']==expected_version and info['Requirements']==['DVCustomCarLoader'] and not info.get('EntryMethod'), expected_version+' remains a CCL-only pack with no runtime entry point')
result=dict(bundle_sha256=hashlib.sha256(bundle.read_bytes()).hexdigest(),checks=checks,failures=sum(not c['passed'] for c in checks))
(out/'lights_buzzer_export_audit.json').write_text(json.dumps(result,indent=2))
print(len(checks),'light/buzzer export checks;',result['failures'],'failures')
for c in checks:
    if not c['passed']: print('FAIL',c['check'])
sys.exit(bool(result['failures']))
