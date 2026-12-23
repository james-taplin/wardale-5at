"""Read exported serialized data directly, without Editor callbacks or mutation."""
import collections
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/asset_reader'))
import UnityPy

RELEASE = ROOT / 'build_out/release092_native_states_final'
PATH = RELEASE / 'Wardale 5AT/ccl_bundle'
env = UnityPy.load(str(PATH))
objects = {o.path_id: o for o in env.objects}
trees = {}
checks = []

def tree(pid):
    if pid not in trees:
        trees[pid] = objects[pid].read_typetree()
    return trees[pid]

def pid(ref):
    assert ref['m_FileID'] == 0, 'Unexpected external reference'
    return ref['m_PathID']

def data(ref):
    return tree(pid(ref))

def check(ok, message):
    checks.append({'pass': bool(ok), 'message': message})
    if not ok:
        raise AssertionError(message)

classes = collections.defaultdict(list)
for o in env.objects:
    if o.type.name == 'MonoBehaviour':
        d = tree(o.path_id)
        classes[data(d['m_Script'])['m_ClassName']].append(o.path_id)

def components(go):
    return [pid(x['component']) for x in tree(go)['m_Component']]

def descendants(go):
    yield go
    for c in components(go):
        if objects[c].type.name == 'Transform':
            for child in tree(c)['m_Children']:
                yield from descendants(pid(data(child)['m_GameObject']))

def class_of(c):
    return data(tree(c)['m_Script'])['m_ClassName'] if objects[c].type.name == 'MonoBehaviour' else objects[c].type.name

pack = tree(classes['CustomCarPack'][0])
check(pack['Version'] == '0.9.2', 'export version 0.9.2')
cars = [data(x) for x in pack['Cars']]
check({c['id'] for c in cars} == {'PROTO5AT', 'PROTO5AT_tender'}, 'exact canonical vehicle IDs')
paints = [data(x) for x in pack['PaintSubstitutions']]
check({x['Paint'] for x in paints} == {'DVRT', 'DVRT_New', 'Null'}, 'two native liveries plus sand action')
sand = next(x for x in paints if x['Paint'] == 'Null')
check(len(sand['_originals']) == len(sand['_substitutes']) == 2, 'sand targets exterior atlases only')
for p in paints:
    check(len(p['_originals']) == len(p['_substitutes']) == len(p['Substitutions']), p['Paint'] + ' paint serialized arrays agree')

coverage = {}
for car in cars:
    check(len(car['liveries']) == 1, car['id'] + ' one spawnable variant')
    variant = data(car['liveries'][0])
    check(variant['id'] == car['id'], car['id'] + ' retained variant identity')
    root = pid(variant['prefab'])
    handler_ids = [c for c in components(root) if class_of(c) == 'ExplosionModelHandlerProxy']
    check(len(handler_ids) == 1, car['id'] + ' one template native appearance handler')
    h = tree(handler_ids[0])
    check(len(h['mats']) == len(h['affectedGosLengths']) == len(h['materialSwaps']), car['id'] + ' flat and public material tables agree')
    check(sum(h['affectedGosLengths']) == len(h['affectedGos']), car['id'] + ' group lengths cover targets')
    targets = [pid(x) for x in h['affectedGos']]
    check(len(set(targets)) == len(targets) > 0, car['id'] + ' disjoint nonempty native target list')
    for go in targets:
        renderers = [c for g in descendants(go) for c in components(g) if objects[c].type.name == 'MeshRenderer']
        check(len(renderers) == 1 and pid(tree(renderers[0])['m_GameObject']) == go, car['id'] + ' exact single-renderer leaf ' + tree(go)['m_Name'])
        check(len(tree(renderers[0])['m_Materials']) == 1, car['id'] + ' slot-zero-only native target')
    coverage[car['id']] = {'targets': len(targets), 'groups': len(h['mats'])}
    for mat in h['mats']:
        check(data(mat)['m_Name'].startswith('SOL_Exploded_'), car['id'] + ' bound burnt material')
    check(len(h['gameObjectsToDisable']) == 1 and data(h['gameObjectsToDisable'][0])['m_Name'] == '5AT lighting', car['id'] + ' native lighting disable/repair reference')
    if car['id'] == 'PROTO5AT':
        windows = [c for c in components(root) if class_of(c) == 'WindowsBreakingControllerProxy']
        check(len(windows) == 1, 'engine persistent native window breaker')
        w = tree(windows[0])
        for field in ['brokenWindowsPrefab', 'windowsRenderGO', 'brokenWindowsRenderGO']:
            check(pid(w[field]) in objects, 'window ' + field + ' resolves')
        check(len(w['windowColliders']) > 0 and all(pid(x) in objects for x in w['windowColliders']), 'dedicated window collider references resolve')
    for field in ['explodedInteriorPrefab', 'explodedExternalInteractablesPrefab']:
        go = pid(variant[field])
        if go:
            types = [class_of(c) for g in descendants(go) for c in components(g)]
            check('TrainCarPaintProxy' not in types and 'MaterialSet' not in types, car['id'] + ' ' + field + ' cannot restore ordinary paint')
            check(not any(t in ('Gauge','GaugeLagging','GaugeDelta','IndicatorEmissionProxy') for t in types), car['id'] + ' ' + field + ' no active damaged gauge/emission writer')

sounds = collections.Counter()
for car in cars:
    v = data(car['liveries'][0])
    for field in ['interiorPrefab','externalInteractablesPrefab','explodedInteriorPrefab','explodedExternalInteractablesPrefab']:
        root = pid(v[field])
        if not root:
            continue
        for go in descendants(root):
            for c in components(go):
                if class_of(c) != 'SoundGrabber':
                    continue
                d = tree(c)
                target = pid(d['ScriptToAffect'])
                # Window break grabber is additional, not a physical control.
                if target == 0 or class_of(target) == 'WindowsBreakingControllerProxy':
                    continue
                check(pid(tree(target)['m_GameObject']) == go, 'native sound targets own control')
                aliases = json.loads(d['_json'])
                check(len(aliases) > 0, 'serialized audio aliases nonempty')
                check([(x['FieldName'],x['ReplacementName']) for x in aliases] == [(x['FieldName'],x['ReplacementName']) for x in d['Replacements']], 'audio JSON and authoring table agree')
                sounds['exploded' if field.startswith('exploded') else 'normal'] += 1
check(sounds == {'normal':43,'exploded':43}, '43 normal and 43 exploded control sound tables exported')

burn_count = 0
for o in env.objects:
    if o.type.name != 'Material':
        continue
    d = tree(o.path_id)
    if not d['m_Name'].startswith('SOL_Exploded_'):
        continue
    burn_count += 1
    keywords = set(d['m_ShaderKeywords'].split())
    colors = dict(d['m_SavedProperties']['m_Colors'])
    spec = colors['_SpecColor']
    check(all(spec[k] == 0 for k in ('r','g','b')), d['m_Name'] + ' zero specular RGB')
    check('_EMISSION' not in keywords and {'_SPECULARHIGHLIGHTS_OFF','_GLOSSYREFLECTIONS_OFF'} <= keywords, d['m_Name'] + ' no emission/specular highlights/reflections')

# Compare native vehicle properties directly against the installed baseline.
baseline = UnityPy.load(r'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT\ccl_bundle')
base_cars = {}
for o in baseline.objects:
    if o.type.name == 'MonoBehaviour':
        d = o.read_typetree()
        s = o.assets_file.objects.get(d['m_Script']['m_PathID'])
        if s and s.read().m_ClassName == 'CustomCarType':
            base_cars[d['id']] = d
for car in cars:
    for field in ['mass','bogieSuspensionMultiplier','rollingResistanceCoefficient','wheelSlidingFrictionCoefficient','wheelslipFrictionCoefficient','brakes','damage']:
        check(car[field] == base_cars[car['id']][field], car['id'] + ' baseline ' + field + ' unchanged')

report = {'bundle':str(PATH), 'sha256':hashlib.sha256(PATH.read_bytes()).hexdigest(), 'checks':len(checks), 'failures':0, 'coverage':coverage, 'sounds':dict(sounds), 'burn_materials':burn_count, 'scope':'Exported serialized reference/material/control tables and baseline vehicle properties. No live game/save/listening claim.', 'results':checks}
destination = RELEASE / 'checks/raw-exported-audit.json'
destination.write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='results'}, indent=2))
