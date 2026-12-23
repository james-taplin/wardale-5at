"""Verify fuel instruments and lubricator in the actual exported CCL bundle."""
from pathlib import Path
import sys, json, hashlib
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools/asset_reader'))
import UnityPy
out = root / (sys.argv[1] if len(sys.argv) > 1 else 'build_out/test18_fuel_indicators')
env = UnityPy.load(str(out / 'PROTO 5AT/ccl_bundle'))
records = []
for obj in env.objects:
    if obj.type.name != 'MonoBehaviour': continue
    data = obj.read()
    try: name = data.m_Script.read().m_ClassName
    except Exception: continue
    go = data.m_GameObject.read().m_Name if data.m_GameObject.m_PathID else None
    records.append((name, obj.read_typetree(), go, obj))
checks = []
def check(ok, msg): checks.append(dict(passed=bool(ok), check=msg))
def get(name, id=None, go=None):
    return [(d, o) for n, d, g, o in records if n == name and (id is None or d.get('ID') == id) and (go is None or g == go)]
refs = {r['portReferenceId']:r['portId'] for d, _ in get('SimConnectionsDefinitionProxy') for r in d['portReferenceConnections']}
toggle, _ = get('ToggleSwitchProxy', go='Control lubricator')[0]
check(toggle['jointLimitMin'] == 0 and toggle['jointLimitMax'] == 90, 'Lubricator quarter-turn native toggle')
check(not get('Screw', go='Control lubricator'), 'No lubricator full-wheel axis')
check(len(get('ToggleSwitchUseKeyboardInputProxy', go='Control lubricator')) == 1, 'Native lubricator toggle keyboard input')
feed, _ = get('InteractablePortFeederProxy', go='Control lubricator')[0]
check(feed['portId'] == 'lubricatorControl.EXT_IN', 'Lubricator keeps its native simulation input')
state, _ = get('ConstantMultiplierOffsetDefinition', 'fiveATFuelCutState')[0]
check(state['Multiplier'] == -1 and state['Offset'] == 1, 'Warning is inverse tender master state')
check(refs['fiveATFuelCutState.IN'] == 'fiveATOilSupply.MASTER', 'Warning follows tender master')
gate, _ = get('TickingOutputDefinition', 'fiveATFuelCutSignal')[0]
check(gate['PowerFuseId'] == 'fiveATFuse.MAIN' and gate['TickingTime'] == 0, 'Warning is gated by MAIN')
check(refs['fiveATFuelCutSignal.INPUT'] == 'fiveATFuelCutState.OUT', 'MAIN gates tender-cut indication')
load, _ = get('ConstantMultiplierOffsetDefinition', 'fiveATFuelCutLoad')[0]
check(load['Multiplier'] == .5 and load['Offset'] == 0, 'Warning draws 0.5 W while lit')
check(refs['fiveATFuelCutLoad.IN'] == 'fiveATFuelCutState.OUT' and refs['fiveATPowerSum.P3'] == 'fiveATFuelCutLoad.OUT', 'Warning demand reaches native battery power ledger')
rate, _ = get('ConstantMultiplierOffsetDefinition', 'fiveATFuelMeterRate')[0]
check(abs(rate['Multiplier'] - 2380000/.143/(43000000*.85)*60) < 1e-4 and rate['Offset'] == 0, 'Meter scaled in litres per minute')
check(refs['fiveATFuelMeterRate.IN'] == 'oilBurner.STOKING_NORMALIZED', 'Meter uses native smoothed feed rate')
check(refs['fiveATFuelFlow.A'] == 'fiveATFuelMeterRate.OUT' and refs['fiveATFuelFlow.B'] == 'fiveATFuelAvailablePositive.OUT', 'Empty-resource gate applied to metered rate')
gauge, obj = get('IndicatorGaugeProxy', go='Fuel flow gauge')[0]
check(gauge['minValue'] == 0 and gauge['maxValue'] == 30 and gauge['minAngle'] == -135 and gauge['maxAngle'] == 135, 'Calibrated 0..30 L/min needle sweep')
needle = obj.assets_file.objects[gauge['needle']['m_PathID']].read()
check(needle.m_GameObject.read().m_Name == 'Needle', 'Gauge rotates only its independent needle')
reader, _ = get('IndicatorPortReaderProxy', go='Fuel flow gauge')[0]
check(reader['portId'] == 'fiveATFuelFlow.MUL_OUT' and reader['valueMultiplier'] == 1, 'Gauge reads the metered-flow graph')
reader, _ = get('IndicatorPortReaderProxy', go='Red lens')[0]
check(reader['portId'] == 'fiveATFuelCutSignal.OUTPUT', 'Lens reads MAIN-gated warning')
emission, _ = get('IndicatorEmissionProxy', go='Red lens')[0]
check(emission['binary'] and emission['lag'] == 0 and len(emission['renderers']) == 1 and emission['renderers'][0]['m_PathID'] != 0, 'Native binary warning emission has a real renderer')
result = dict(bundle_sha256=hashlib.sha256((out/'PROTO 5AT/ccl_bundle').read_bytes()).hexdigest(), checks=checks, failures=sum(not c['passed'] for c in checks))
(out/'fuel_indicators_export_audit.json').write_text(json.dumps(result, indent=2))
print(f"Fuel instrument export audit: {len(checks)} checks, {result['failures']} failures")
for c in checks:
    if not c['passed']: print('FAIL', c['check'])
sys.exit(bool(result['failures']))
