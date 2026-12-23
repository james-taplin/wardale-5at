"""Independent 0.9.5 -> 0.9.6 protected-data and package checks."""
from pathlib import Path
import collections
import hashlib
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
helpers = (ROOT / 'tools/audit_builtin094.py').read_text()
exec(compile(helpers[:helpers.index('b=Bundle(a.baseline)')], 'bundle_audit_helpers', 'exec'))

class ReleaseBundle(Bundle):
    def tree(self, ident):
        data=super().tree(ident)
        if self.objects[ident].type.name=='Material':
            pointer=data['m_Shader']
            shader=super().tree(pointer['m_PathID']) if not pointer['m_FileID'] else {}
            if shader.get('m_ParsedForm',{}).get('m_Name')=='5AT/Dry Interior':
                values=data['m_SavedProperties']['m_TexEnvs']
                additions=[v for k,v in values if k=='_OcclusionMap']
                for value in additions:
                    assert value==dict(m_Texture=dict(m_FileID=0,m_PathID=0),
                                       m_Scale=dict(x=1.0,y=1.0),m_Offset=dict(x=0.0,y=0.0)), value
                data=dict(data)
                data['m_SavedProperties']=dict(data['m_SavedProperties'])
                data['m_SavedProperties']['m_TexEnvs']=[(k,v) for k,v in values if k!='_OcclusionMap']
        return data

baseline, candidate = ReleaseBundle(a.baseline), ReleaseBundle(a.candidate)
results = []

def record(passed, label, **details):
    results.append(dict(passed=bool(passed), check=label, **details))

for kind in ['Mesh', 'Texture2D', 'AnimationClip', 'AnimatorController', 'Animator', 'Light', 'Material']:
    old, new = baseline.inventory(kind), candidate.inventory(kind)
    note=''
    if kind=='Material':
        names={'SOL_Exploded_InfoPlate','SOL_Exploded_MUCable','SOL_Exploded_AirHose'}
        removed=[o for o in baseline.env.objects if o.type.name=='Material' and baseline.tree(o.path_id)['m_Name'] in names]
        assert len(removed)==3
        assert not any(o.type.name=='Material' and candidate.tree(o.path_id)['m_Name'] in names for o in candidate.env.objects)
        for obj in removed:
            old[digest(baseline.norm(baseline.tree(obj.path_id)))]-=1
        old=+old
        note=' except the three now-unreferenced burned preview/plate materials'
    record(old == new, kind + ': complete normalized data unchanged'+note,
           baseline=sum(old.values()), candidate=sum(new.values()),
           removed=sum((old-new).values()), added=sum((new-old).values()))

def components(bundle, select):
    rows = collections.Counter()
    for obj in bundle.env.objects:
        if obj.type.name != 'MonoBehaviour':
            continue
        data = bundle.tree(obj.path_id)
        cls = bundle.tree(data['m_Script']['m_PathID'])['m_ClassName']
        if cls=='InteriorNonStandardLayerProxy' and '/5AT glass collision@' in bundle.identity(obj.path_id):
            continue  # Replaced by the stock walkable/items branch layer setup.
        if select(cls, data):
            rows[digest(bundle.norm(data))] += 1
    return rows

# Appearance tables/window collider references are intentionally changed.
# Every simulation definition, feeder, control, port reader, animation reader,
# lamp controller, licence, catalogue and canonical vehicle identity remains.
protected = lambda cls, data: cls not in {
    'ExplosionModelHandlerProxy', 'WindowsBreakingControllerProxy',
    'CustomCarPack', 'TrainCarPaintProxy', 'MaterialSet'
}
old, new = components(baseline, protected), components(candidate, protected)
def component_diff(bundle, missing):
    rows=[]
    for obj in bundle.env.objects:
        if obj.type.name != 'MonoBehaviour': continue
        data=bundle.tree(obj.path_id)
        cls=bundle.tree(data['m_Script']['m_PathID'])['m_ClassName']
        key=digest(bundle.norm(data))
        if protected(cls,data) and key in missing:
            rows.append(dict(cls=cls, identity=bundle.identity(obj.path_id), data=bundle.norm(data)))
    return rows
record(old == new, 'all remaining MonoBehaviour data unchanged',
       baseline=sum(old.values()), candidate=sum(new.values()),
       removed=sum((old-new).values()), added=sum((new-old).values()),
       removed_records=component_diff(baseline,old-new), added_records=component_diff(candidate,new-old))

def sim_rows(bundle):
    return components(bundle, lambda cls, data: bool(data.get('ID')) or cls in {
        'SimConnectionsDefinitionProxy', 'SimComponentDefinitionProxy',
        'BroadcastPortDefinition', 'BroadcastPortDefinitionProxy'
    })

record(sim_rows(baseline) == sim_rows(candidate), 'complete native simulation and connection graph unchanged')
old_shader=(ROOT/'reference/cp65_repaint_damage/baseline/Shaders/5ATDryInterior.shader').read_text()
new_shader=(ROOT/'unity_src/Shaders/5ATDryInterior.shader').read_text()
record(old_shader[old_shader.index('    SubShader'):]==new_shader[new_shader.index('    SubShader'):],
       'Dry Interior surface shader code unchanged; only the inert compatibility property is added')

def render_data(bundle):
    return bundle.inventory('MeshFilter'), bundle.inventory('MeshRenderer')

def render_differences(kind):
    old=baseline.inventory(kind);new=candidate.inventory(kind)
    def rows(bundle,missing):
        return [dict(identity=bundle.identity(o.path_id), data=bundle.norm(bundle.tree(o.path_id)))
                for o in bundle.env.objects if o.type.name==kind and digest(bundle.norm(bundle.tree(o.path_id))) in missing]
    return dict(removed=rows(baseline,old-new), added=rows(candidate,new-old))
record(render_data(baseline) == render_data(candidate), 'all render meshes, slots and material bindings unchanged',
       details={kind:render_differences(kind) for kind in ['MeshFilter','MeshRenderer']})

info = json.loads((a.candidate.parent / 'Info.json').read_text(encoding='utf-8-sig'))
record(info['Id'] == 'PROTO5AT' and info['Version'] == '0.9.6', 'same canonical mod ID and new version')
record(info['Requirements'] == ['DVCustomCarLoader', 'DVCustomLicenses'], 'main requirements unchanged')
record('EntryMethod' not in info and not list(a.candidate.parent.rglob('*.dll')), 'main has no runtime DLL/entrypoint')
record(not list(a.candidate.parent.rglob('skin.json')), 'main no longer carries early-rejected skin definitions')

compat = a.candidate.parent.parent / 'Wardale 5AT Builtin Paints'
compat_info = json.loads((compat / 'Info.json').read_text())
record(compat_info['Id'] == 'PROTO5AT_BuiltinPaints'
       and set(compat_info['Requirements']) == {'SkinManagerMod', 'PROTO5AT-0.9.6'}
       and 'EntryMethod' not in compat_info and not list(compat.rglob('*.dll')),
       'optional compatibility is a standard data-only mod loaded after the vehicle')
configs = list(compat.rglob('skin.json'))
record(len(configs) == 6, 'six existing-theme/car combinations, no new themes')
for path in configs:
    data = json.loads(path.read_text())
    group = 'tender' if data['CarId'] == 'PROTO5AT_tender' else 'engine'
    old_folder = a.baseline.parent / 'BuiltinPaints' / (data['Name'] + '_' + group)
    record(data == json.loads((old_folder / 'skin.json').read_text()),
           'unchanged standard skin identity: ' + path.parent.name)
    for channel in ['albedo', 'metallic', 'normal']:
        name = '5AT_' + group + '_' + channel + '.png'
        record((path.parent / name).read_bytes() == (old_folder / name).read_bytes(),
               'exact original 2K artwork: ' + path.parent.name + '/' + name)

report = dict(version='0.9.6', baseline_sha256=sha(a.baseline.read_bytes()),
              candidate_sha256=sha(a.candidate.read_bytes()),
              checks=len(results), failures=sum(not row['passed'] for row in results), results=results,
              intentional_changes='Imported destruction target table, native glass collider ownership, inert Dry Interior shader compatibility property, optional paint data load ordering and release metadata. Lifecycle behavior is verified by separate native fixtures.')
a.out.parent.mkdir(parents=True, exist_ok=True)
a.out.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(dict(checks=report['checks'], failures=report['failures'],
                      failed=[r for r in results if not r['passed']]), indent=2))
sys.exit(bool(report['failures']))
