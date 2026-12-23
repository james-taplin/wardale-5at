"""Read-only pre3/pre4 preservation audit: geometry, other controls, physics, PCM."""
from pathlib import Path
import collections
import json

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / 'tools/audit_exhaust_repair098.py').read_text()
exec(compile(source[:source.index('before, after = StrictBundle(')], 'strict_asset_helpers', 'exec'))
original_norm = StrictBundle.norm
def norm(self, value):
    if isinstance(value, tuple):
        return [self.norm(v) for v in value]
    return original_norm(self, value)
StrictBundle.norm = norm
before, after = StrictBundle(a.baseline), StrictBundle(a.candidate)
results = []
def check(ok, label, **details):
    results.append(dict(passed=bool(ok), check=label, **details))

def cls(bundle, obj):
    if obj.type.name != 'MonoBehaviour':
        return obj.type.name
    return bundle.tree(bundle.tree(obj.path_id)['m_Script']['m_PathID']).get('m_ClassName', '')

helpers = {'fiveATBurnerSequenceOffset', 'fiveATBurnerSequenceSquare', 'fiveATBurnerSequenceActive'}
retired_audio = {'5AT_start_accepted_relay', '5AT_starter_off_clunk', '5AT_ignition_sparks_loop',
                 '5at_single_note_hooter_loop', '5AT_starting_burner'}
new_audio = {'5AT_burner_on', '5AT_burner_priming_loop', '5AT_burner_sparks_loop',
             '5AT_burner_flame_catch', '5AT_burner_burning_loop', '5AT_burner_off',
             '5at_single_note_hooter_pre4_body_loop', '5at_single_note_hooter_pre4_top_octave_loop'}

def stable(bundle, obj):
    return bundle.norm(raw_stable(bundle, obj))

# No geometry/material/collision/animation exclusion: they must all remain exact.
for kind in ['Mesh', 'Texture2D', 'Material', 'Shader', 'MeshFilter', 'MeshRenderer',
             'SkinnedMeshRenderer', 'BoxCollider', 'MeshCollider', 'SphereCollider',
             'CapsuleCollider', 'AnimationClip', 'AnimatorController', 'Animator', 'LODGroup', 'Light']:
    def inventory(b):
        return collections.Counter(digest(stable(b, o)) for o in b.env.objects if o.type.name == kind)
    old, new = inventory(before), inventory(after)
    check(old == new, 'complete protected ' + kind + ' content unchanged',
          baseline=sum(old.values()), candidate=sum(new.values()), removed=sum((old-new).values()), added=sum((new-old).values()))

def control_rows(b):
    rows = {}
    for obj in b.env.objects:
        if obj.type.name != 'MonoBehaviour' or not b.goid(obj.path_id):
            continue
        path = b.pathgo(b.goid(obj.path_id))
        if '/Controls@' not in path and '/Controls/' not in path:
            continue
        data = raw_stable(b, obj)
        typ = cls(b, obj)
        whistle = b.tree(b.goid(obj.path_id)).get('m_Name') == 'Control whistle'
        if whistle and typ == 'LeverProxy':
            for field in ['rigidbodyMass', 'jointSpring', 'jointDamper']:
                data.pop(field)
        elif whistle and typ in {'PhysicsTorqueKeyboardInputProxy', 'PhysicsForceKeyboardInputProxy'}:
            data.pop('forceVector')
            data['m_Script'] = 'declared native momentary whistle force input'
        identity = b.identity(obj.path_id)
        if whistle and typ in {'PhysicsTorqueKeyboardInputProxy', 'PhysicsForceKeyboardInputProxy'}:
            identity = 'declared momentary whistle input@' + path
        if identity in rows:
            raise ValueError('Ambiguous control identity: ' + identity)
        rows[identity] = b.norm(data)
    return rows

old_controls, new_controls = control_rows(before), control_rows(after)
check(bool(old_controls), 'control preservation covers the actual normal and destroyed control hierarchies', records=len(old_controls))
check(old_controls.keys() == new_controls.keys(), 'complete control-component identity set unchanged')
for name in sorted(old_controls.keys() | new_controls.keys()):
    check(old_controls.get(name) == new_controls.get(name), 'other control properties/input/ownership unchanged: ' + name)

def simulation_rows(b):
    rows = {}
    for obj in b.env.objects:
        if obj.type.name != 'MonoBehaviour' or not b.goid(obj.path_id):
            continue
        go = b.tree(b.goid(obj.path_id)); data = raw_stable(b, obj)
        if 'ID' not in data and cls(b, obj) != 'SimConnectionsDefinitionProxy':
            continue
        if data.get('ID') in helpers:
            continue
        if cls(b, obj) == 'SimConnectionsDefinitionProxy':
            data['executionOrder'] = [p for p in data['executionOrder'] if b.tree(p['m_PathID']).get('ID') not in helpers]
            data['portReferenceConnections'] = [r for r in data['portReferenceConnections'] if r['portReferenceId'].split('.')[0] not in helpers]
            if 'portReferenceConnectionsJson' in data:
                data['portReferenceConnectionsJson'] = [r for r in json.loads(data['portReferenceConnectionsJson'])
                                                        if r['portReferenceId'].split('.')[0] not in helpers]
        rows[b.identity(obj.path_id)] = b.norm(data)
    return rows
old_sim, new_sim = simulation_rows(before), simulation_rows(after)
check(len(old_sim) >= 154, 'simulation comparison covers both complete engine and tender', records=len(old_sim))
check(old_sim.keys() == new_sim.keys(), 'existing simulation identity set unchanged apart from three named audio-only helpers')
for name in sorted(old_sim.keys() | new_sim.keys()):
    check(old_sim.get(name) == new_sim.get(name), 'existing simulation parameters/connections unchanged: ' + name)

def protected_audio(b):
    rows = {}
    for obj in b.env.objects:
        if obj.type.name not in {'MonoBehaviour', 'AudioSource'} or not b.goid(obj.path_id):
            continue
        path = b.pathgo(b.goid(obj.path_id))
        if 'PROTO5AT_Sound@' not in path:
            continue
        if any(name in path for name in ['Original 5AT single bell hooter@', '5AT starter sequence feedback@',
                                         'Electric starting burner@', '/Fire@']):
            continue
        data = raw_stable(b, obj)
        if 'Electric draught fan@' in path and cls(b, obj) == 'AudioLayerProxy':
            # Only these two curves may change; fan master/source/PCM stay protected.
            data.pop('volumeCurve')
            data.pop('pitchCurve')
        rows[b.identity(obj.path_id)] = b.norm(data)
    return rows
old_audio_config, new_audio_config = protected_audio(before), protected_audio(after)
check(len(old_audio_config) > 50, 'preservation includes complete accepted exhaust and other audio configuration', records=len(old_audio_config))
check(old_audio_config.keys() == new_audio_config.keys(), 'all other native audio component identities retained')
for name in sorted(old_audio_config.keys() | new_audio_config.keys()):
    check(old_audio_config.get(name) == new_audio_config.get(name), 'accepted exhaust/fan/other audio configuration unchanged: ' + name)

def clips(b):
    return {b.tree(o.path_id)['m_Name']: stable(b, o) for o in b.env.objects if o.type.name == 'AudioClip'}
old_clips, new_clips = clips(before), clips(after)
check(set(old_clips)-set(new_clips) <= retired_audio, 'only declared superseded whistle/burner clips removed', removed=sorted(set(old_clips)-set(new_clips)))
check(set(new_clips)-set(old_clips) == new_audio, 'exact eight intended new whistle/burner clips', added=sorted(set(new_clips)-set(old_clips)))
for name in sorted(set(old_clips) - retired_audio):
    check(old_clips[name] == new_clips.get(name), 'accepted fan/exhaust/other PCM and import metadata unchanged: ' + name)
check(sum(name.startswith('5at_') for name in old_clips if name not in retired_audio) >= 45,
      'all 36 exhaust pulses and nine running beds are included in protection')
runtime = a.candidate.parent / 'Wardale5ATPaints.dll'
check(sha(runtime.read_bytes()) == 'c77f542d5e761b48147179ccd22b3708588f3ed59a9b8e9b3864eece398fb6b0',
      'runtime DLL unchanged including burner firing/safety logic')
info = json.loads((a.candidate.parent / 'Info.json').read_text())
check(info['Version'] == '1.0-pre4' and info['Requirements'] == ['DVCustomCarLoader', 'DVCustomLicenses'],
      'test candidate identified and dependencies unchanged')
wheel_helper = (ROOT / 'reference/cp95_audio_controls/wheelslip/audit_wheelslip.py').read_text()
wheel_namespace = {'__file__': str(ROOT / 'reference/cp95_audio_controls/wheelslip/audit_wheelslip.py')}
exec(compile(wheel_helper[:wheel_helper.index('values={')], 'read_only_wheel_fields', 'exec'), wheel_namespace)
wheel_before = wheel_namespace['extract'](a.baseline)['rows']
wheel_after = wheel_namespace['extract'](a.candidate)['rows']
check(bool(wheel_before) and wheel_before == wheel_after,
      'all selected car mass/wheel/friction, traction, sander and cylinder calibration fields unchanged',
      records=len(wheel_before))
report = dict(baseline=str(a.baseline), candidate=str(a.candidate), baseline_sha256=sha(a.baseline.read_bytes()),
              candidate_sha256=sha(a.candidate.read_bytes()), checks=len(results), failures=sum(not r['passed'] for r in results),
              scope='Complete geometry/material/collider/animation inventories; all control components with only whistle mass/spring/damper/key force allowed; all existing engine/tender simulation definitions and connections with only three presentation helpers added; original fan and all exhaust PCM protected.',
              limits='Content preservation only; native audio lifecycle and physical whistle response are checked separately.', results=results)
a.out.parent.mkdir(parents=True, exist_ok=True)
a.out.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({k: report[k] for k in ['candidate_sha256', 'checks', 'failures']}, indent=2))
for row in results:
    if not row['passed']:
        print('FAIL', row['check'])
raise SystemExit(bool(report['failures']))
