"""Independent focused preservation audit; never edits production or installed files."""
from pathlib import Path
import argparse, collections, hashlib, json, re, sys

R = Path(__file__).resolve().parents[1]
BASE = R / 'build_out/release0210_model_panel_paint_final/Wardale 5AT'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('candidate', nargs='?', type=Path, default=R / 'build_out/release0211_undercarriage_candidate/Wardale 5AT', help='Candidate pack directory containing ccl_bundle')
parser.add_argument('--report-dir', type=Path, default=R / 'reference/cp54_undercarriage/preservation_audit', help='Directory for independent report.json/checks.txt; does not change the pack')
parser.add_argument('--full-wheel-lods', action='store_true', help='Require the approved fix: exactly18 wheel LOD references reuse their full-detail parent mesh/material slots; allow their unused decimated assets to disappear')
args = parser.parse_args()
CAND, OUT = args.candidate.resolve(), args.report_dir.resolve()
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(R / 'tools/asset_reader'))
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=lambda b: bytes(b).hex()).encode()).hexdigest()

checks = []
details = {}
def check(ok, label, detail=None):
    checks.append({'passed': bool(ok), 'check': label})
    if detail is not None:
        details[label] = detail

def meshname(name):
    return re.sub(r'_underframe$', '', name)

def tree(obj):
    return obj.read_typetree()

def classname(obj):
    return obj.read().m_Script.read().m_ClassName

_path_cache = {}
def gopath(go):
    key = (id(go.assets_file), go.path_id)
    if key not in _path_cache:
        d = go.read()
        transform = next(c.read() for c in d.m_Components if go.assets_file.objects[c.path_id].type.name in ('Transform', 'RectTransform'))
        parent = transform.m_Father
        _path_cache[key] = (gopath(go.assets_file.objects[parent.read().m_GameObject.path_id]) + '/' if parent.path_id else '') + d.m_Name
    return _path_cache[key]

def objkey(obj):
    d = obj.read()
    if hasattr(d, 'm_GameObject') and d.m_GameObject.path_id:
        return gopath(obj.assets_file.objects[d.m_GameObject.path_id])
    t = tree(obj)
    return t.get('ID') or t.get('id') or t.get('m_Name') or t.get('m_ParsedForm', {}).get('m_Name') or ''

_mat_cache = {}
def norm(value, obj):
    if isinstance(value, dict):
        if set(value) == {'m_FileID', 'm_PathID'}:
            target = obj.assets_file.objects.get(value['m_PathID']) if not value['m_FileID'] else None
            if target:
                typ = target.type.name
                name = objkey(target)
                result = {'type': typ, 'name': meshname(name) if typ == 'Mesh' else name}
                if typ == 'Material':
                    key = (id(target.assets_file), target.path_id)
                    if key not in _mat_cache:
                        _mat_cache[key] = digest(norm(tree(target), target))
                    result['materialProperties'] = _mat_cache[key]
                return result
            return {'external': value['m_FileID'], 'null': not value['m_PathID']}
        return {k: norm(json.loads(v), obj) if k.lower().endswith('json') and isinstance(v, str) and v else norm(v, obj)
                for k, v in value.items() if k not in ('m_GameObject', 'm_Script')}
    if isinstance(value, list):
        return [norm(v, obj) for v in value]
    return value

initial_candidate_hash = sha(CAND / 'ccl_bundle')
old = UnityPy.load(str(BASE / 'ccl_bundle'))
new = UnityPy.load(str(CAND / 'ccl_bundle'))

def inventory(env, typ):
    rows = collections.Counter()
    for obj in env.objects:
        if obj.type.name != typ:
            continue
        d = tree(obj)
        if typ == 'Texture2D':
            d = {k: d.get(k) for k in ('m_Name', 'm_Width', 'm_Height', 'm_TextureFormat', 'm_ColorSpace', 'm_MipCount')}
            d['imageBytes'] = hashlib.sha256(obj.read().get_image_data()).hexdigest()
        else:
            d = norm(d, obj)
        rows[(objkey(obj), digest(d))] += 1
    return rows

for typ in ('Texture2D', 'AnimationClip', 'AnimatorController', 'Animator', 'AudioClip', 'AudioSource', 'Light', 'TextMesh'):
    a, b = inventory(old, typ), inventory(new, typ)
    check(a == b, typ + ' full data retained', {'old': sum(a.values()), 'new': sum(b.values()), 'removed': [str(x) for x in a-b], 'added': [str(x) for x in b-a]})

# Existing LOD components must remain unchanged. New groups are visual culling
# only and may register the same renderer at more than one distance.
a, b = inventory(old, 'LODGroup'), inventory(new, 'LODGroup')
check(not a-b, 'All original LODGroup data retained')
check(all('[5AT brakes]' in path or '5AT mainframe additions' in path or '5AT leading frame additions' in path for path, _ in b-a), 'New LODGroups confined to new visual assemblies', {'added': sum((b-a).values())})

def component_inventory(env, cls, ignore=()):
    rows = collections.Counter()
    for obj in env.objects:
        if obj.type.name == 'MonoBehaviour' and classname(obj) == cls:
            d = {k: v for k, v in tree(obj).items() if k not in ignore}
            rows[(objkey(obj), digest(norm(d, obj)))] += 1
    return rows

old_classes = {classname(o) for o in old.objects if o.type.name == 'MonoBehaviour'}
new_classes = {classname(o) for o in new.objects if o.type.name == 'MonoBehaviour'}
add_classes = {'IndicatorSliderProxy', 'IndicatorBrakeCylinderReaderProxy', 'ExtraBrakeRenderers'}
check(new_classes-old_classes <= add_classes, 'Only permitted native visual brake component classes added', sorted(new_classes-old_classes))
for cls in sorted(old_classes | new_classes):
    if cls == 'CustomCarPack':
        a = component_inventory(old, cls, ('Version',))
        b = component_inventory(new, cls, ('Version',))
        check(a == b, 'CustomCarPack identities/dependencies/theme registrations retained; version only changes')
    elif cls == 'MaterialSet':
        fields = ('Replacements', '_renderers', '_indexes')
        a, b = component_inventory(old, cls, fields), component_inventory(new, cls, fields)
        check(a == b, 'MaterialSet originals/paint roles retained; targeted frame paint removal checked separately')
        def paint_targets(env):
            rows = collections.Counter()
            for o in env.objects:
                if o.type.name != 'MonoBehaviour' or classname(o) != 'MaterialSet':
                    continue
                d = tree(o)
                role = digest(norm({k: v for k, v in d.items() if k not in fields}, o))
                for row in norm(d['Replacements'], o):
                    rows[(objkey(o), role, row['Renderer']['name'], row['MaterialIndex'])] += 1
                runtime = norm(d['_renderers'], o)
                check(len(runtime) == len(d['_indexes']) == len(d['Replacements']), 'MaterialSet runtime/authoring target counts agree: ' + objkey(o))
                check([(x['name'], idx) for x, idx in zip(runtime, d['_indexes'])] == [(x['Renderer']['name'], x['MaterialIndex']) for x in norm(d['Replacements'], o)], 'MaterialSet runtime target cache matches authoring: ' + objkey(o))
            return rows
        a, b = paint_targets(old), paint_targets(new)
        removed, added = a-b, b-a
        pattern = r'/(?:leading_bogie_frame_[LR]|leading_bogie_centre|tender_bogie_[FR])(?:/Visual LOD[12])?$'
        check(not added and all(re.search(pattern, key[2]) for key in removed), 'Only newly matte bogie-frame renderers leave native paint targets; every other paint slot retained', {'removed': [key[2] for key in removed], 'added': [key[2] for key in added]})
    elif cls in add_classes:
        a, b = component_inventory(old, cls), component_inventory(new, cls)
        check(not a-b, cls + ' all previous instances/data retained')
        added = b-a
        check(all('[5AT brakes]' in path or cls == 'ExtraBrakeRenderers' for path, _ in added), cls + ' additions restricted to new brake assemblies', {'addedInstances': sum(added.values()), 'paths': [x[0] for x in added]})
    else:
        a, b = component_inventory(old, cls), component_inventory(new, cls)
        check(a == b, cls + ' existing simulation/control/career/paint data retained', {'removed': [x[0] for x in a-b], 'added': [x[0] for x in b-a]})

for cls in ('CustomCarType', 'CustomCarVariant'):
    ids = {tree(o)['id'] for o in new.objects if o.type.name == 'MonoBehaviour' and classname(o) == cls}
    check(ids == {'PROTO5AT', 'PROTO5AT_tender'}, cls + ' exactly two canonical vehicle IDs', sorted(ids))

def transform_inventory(env):
    rows = collections.Counter()
    for obj in env.objects:
        if obj.type.name not in ('Transform', 'RectTransform'):
            continue
        d = tree(obj)
        data = {k: d.get(k) for k in ('m_LocalPosition', 'm_LocalRotation', 'm_LocalScale', 'm_AnchorMin', 'm_AnchorMax', 'm_AnchoredPosition', 'm_SizeDelta', 'm_Pivot')}
        rows[(objkey(obj), digest(data))] += 1
    return rows
a, b = transform_inventory(old), transform_inventory(new)
check(not a-b, 'Every existing transform path/local pose/count retained; controls and pivots not moved', [key[0] for key in a-b])
added_paths = {key[0] for key in b-a}
check(all('[5AT brakes]' in p or '5AT mainframe additions' in p or '5AT leading frame additions' in p for p in added_paths), 'Added transforms confined to requested underframe/brake assemblies', sorted(added_paths))

def collision_inventory(env):
    rows = collections.Counter()
    for obj in env.objects:
        if obj.type.name not in ('BoxCollider', 'MeshCollider', 'CapsuleCollider', 'SphereCollider', 'Rigidbody'):
            continue
        d = tree(obj)
        n = norm(d, obj)
        if obj.type.name == 'MeshCollider' and d['m_Mesh']['m_PathID']:
            mesh = obj.assets_file.objects[d['m_Mesh']['m_PathID']]
            n['actualCollisionMesh'] = {k: tree(mesh).get(k) for k in ('m_VertexData', 'm_IndexBuffer', 'm_SubMeshes')}
        rows[(obj.type.name, objkey(obj), digest(n))] += 1
    return rows
check(collision_inventory(old) == collision_inventory(new), 'Every collider and actual collision-mesh dataset retained; no Rigidbody added')

def objects_by_name(env, typ):
    rows = collections.defaultdict(list)
    for obj in env.objects:
        if obj.type.name == typ:
            rows[tree(obj)['m_Name']].append(obj)
    return rows
old_mats, new_mats = objects_by_name(old, 'Material'), objects_by_name(new, 'Material')
check(set(new_mats)-set(old_mats) == {'5AT_underframe_matte', '5AT_brake_shoe_native'}, 'Exactly two requested underframe/brake materials added', sorted(set(new_mats)-set(old_mats)))
for name, rows in old_mats.items():
    check(collections.Counter(digest(norm(tree(o), o)) for o in rows) == collections.Counter(digest(norm(tree(o), o)) for o in new_mats.get(name, [])), 'Existing material full properties retained: ' + name)

# Check compiled exported shader/material contracts, not only source intent.
under_mats = new_mats.get('5AT_underframe_matte', [])
check(len(under_mats) == 1, 'One shared UV-free underframe material is exported')
for obj in under_mats:
    d = tree(obj)
    shader = obj.assets_file.objects[d['m_Shader']['m_PathID']]
    parsed = tree(shader)['m_ParsedForm']
    check(parsed['m_Name'] == '5AT/Matte Underframe', 'Underframe material references exported custom shader, not plain Standard')
    check(all(p['m_Type'] != 4 for p in parsed['m_PropInfo']['m_Props']), 'Underframe shader exposes no texture/UV properties')
    saved = d['m_SavedProperties']
    check(not saved.get('m_TexEnvs'), 'Underframe material has no authored texture assignments')
    floats = dict(saved['m_Floats'])
    check(floats.get('_Glossiness') == 0 and 0 <= floats.get('_Metallic', 1) <= .1, 'Underframe material is zero-smoothness with restrained metal response')
    for sub in parsed['m_SubShaders']:
        tags = {k.lower(): v.lower() for k, v in sub['m_Tags']['tags']}
        check(tags.get('rendertype') == 'opaque' and tags.get('queue') == 'geometry', 'Exported underframe SubShader is opaque geometry')
        check(tags.get('disablebatching') == 'true', 'Exported underframe SubShader disables batching to preserve object-space rust')
    grabbers = [o for o in new.objects if o.type.name == 'MonoBehaviour' and classname(o) == 'ShaderGrabber']
    check(not grabbers, 'No ShaderGrabber can override the custom underframe shader in this pack')

shader_processor = R / 'reference/cp54_undercarriage/preservation_audit/installed_ShaderProcessor.cs'
shader_text = shader_processor.read_text(encoding='utf-8-sig')
check('name == "Standard" && val.GetFloat("_Mode") == 0f' in shader_text and 'val.shader = EngineShader;' in shader_text,
      'Installed CCL default shader replacement requires literal Standard name; 5AT/Matte Underframe is retained')
details['Installed shader processor evidence'] = {'source': str(shader_processor), 'sourceSHA256': sha(shader_processor),
    'installedImporter': 'B:/SteamLibrary/steamapps/common/Derail Valley/Mods/DVCustomCarLoader/CCL.Importer.dll',
    'importerSHA256': sha(Path('B:/SteamLibrary/steamapps/common/Derail Valley/Mods/DVCustomCarLoader/CCL.Importer.dll')),
    'interpretation': 'Decompiled ApplyDefaultShader replaces only opaque materials whose shader name equals Standard. ReplaceShaderGrabbers targets explicit authoring components; this pack contains none. Static source evidence, not a game execution test.'}

old_meshes, new_meshes = objects_by_name(old, 'Mesh'), objects_by_name(new, 'Mesh')
wheel_lod_pattern = r'^(?:wheelset_(?:leading|driving|trailing)|bogie_wheelset_[12]|tender_wheelset_[1-4])_LOD[12]$'
allowed_missing_wheel_lods = {name for name in old_meshes if re.match(wheel_lod_pattern, name)} if args.full_wheel_lods else set()
if args.full_wheel_lods:
    check(len(allowed_missing_wheel_lods) == 18, 'Exactly18 unused original decimated wheel-LOD assets are permitted to disappear')
changed = []
for name, rows in old_meshes.items():
    post = new_meshes.get(name, []) + new_meshes.get(name + '_underframe', [])
    if name in allowed_missing_wheel_lods and not post:
        check(True, 'Unused decimated wheel-LOD asset omitted after accurate full-mesh reuse: ' + name)
        continue
    check(len(rows) == len(post), 'Original mesh identity/count retained: ' + name)
    if len(rows) != 1 or len(post) != 1:
        continue
    pre, after = rows[0], post[0]
    d0, d1 = tree(pre), tree(after)
    data_keys = ('m_VertexData', 'm_IndexBuffer', 'm_SubMeshes')
    if all(d0.get(k) == d1.get(k) for k in data_keys):
        continue
    changed.append(name)
    check(name.startswith(('chassis_L', 'chassis_R', 'leading_bogie_frame_', 'leading_bogie_centre', 'tender_bogie_')), 'Changed old mesh restricted to frame/brake geometry: ' + name)
    h0, h1 = MeshHandler(pre.read()), MeshHandler(after.read())
    h0.process(); h1.process()
    for attribute in ('m_Vertices', 'm_Normals', 'm_Tangents', 'm_Colors', 'm_VertexCount') + tuple('m_UV' + str(i) for i in range(8)):
        check(getattr(h0, attribute, None) == getattr(h1, attribute, None), name + ' ' + attribute + ' retained')
    before_triangles = collections.Counter(tuple(t) for sub in h0.get_triangles() for t in sub)
    after_triangles = collections.Counter(tuple(t) for sub in h1.get_triangles() for t in sub)
    check(not after_triangles-before_triangles, name + ' old topology only loses legacy brake triangles/reassigns material slots')
    details[name + ' triangle changes'] = {'before': sum(before_triangles.values()), 'after': sum(after_triangles.values()), 'removed': sum((before_triangles-after_triangles).values())}
check(len(changed) == 18, 'Exactly18 legacy chassis/bogie mesh datasets change; three leading-centre datasets retain geometry', changed)
check(len([name for name in new_meshes if name.endswith('_underframe') and name[:-11] in old_meshes]) == 21, 'Exactly21 permitted legacy visual meshes receive derived names/material treatment')

def meshfilter_rows(env):
    rows = collections.defaultdict(list)
    for o in env.objects:
        if o.type.name == 'MeshFilter':
            rows[objkey(o)].append(o)
    return rows
old_filters, new_filters = meshfilter_rows(old), meshfilter_rows(new)
changed_wheel_refs = []
for name, previous_rows in old_filters.items():
    current_rows = new_filters.get(name, [])
    check(len(previous_rows) == len(current_rows), 'Existing MeshFilter hierarchy/duplicate counts retained: ' + name)
    if len(previous_rows) != len(current_rows):
        continue
    pre_inventory = collections.Counter(digest(norm(tree(o), o)) for o in previous_rows)
    post_inventory = collections.Counter(digest(norm(tree(o), o)) for o in current_rows)
    if pre_inventory == post_inventory:
        continue
    check(len(previous_rows) == 1, 'Only uniquely identified wheel-LOD MeshFilter may change: ' + name)
    if len(previous_rows) != 1:
        continue
    previous, current = previous_rows[0], current_rows[0]
    pre_data, post_data = norm(tree(previous), previous), norm(tree(current), current)
    if pre_data == post_data:
        continue
    original_mesh = tree(previous)['m_Mesh']
    original_mesh_name = tree(previous.assets_file.objects[original_mesh['m_PathID']])['m_Name']
    is_wheel_lod = bool(re.match(wheel_lod_pattern, original_mesh_name)) and name.endswith(('/Visual LOD1','/Visual LOD2'))
    check(args.full_wheel_lods and is_wheel_lod, 'Only approved wheel LOD MeshFilter references may change: ' + name)
    if not (args.full_wheel_lods and is_wheel_lod):
        continue
    changed_wheel_refs.append(name)
    parents = new_filters.get(name.rsplit('/', 1)[0], [])
    check(len(parents) == 1, 'Reused wheel LOD has its original full-detail MeshFilter parent: ' + name)
    if len(parents) != 1:
        continue
    parent = parents[0]
    parent_ref = tree(parent)['m_Mesh']
    check(tree(current)['m_Mesh'] == parent_ref, 'Wheel LOD uses exact same serialized mesh reference as parent: ' + name)
    current_mesh = current.assets_file.objects[tree(current)['m_Mesh']['m_PathID']]
    parent_mesh = parent.assets_file.objects[parent_ref['m_PathID']]
    check(tree(current_mesh) == tree(parent_mesh), 'Wheel LOD full mesh dataset exactly equals its parent: ' + name)
    current_renderer = next(c for c in current.read().m_GameObject.read().m_Components if current.assets_file.objects[c.path_id].type.name == 'MeshRenderer')
    parent_renderer = next(c for c in parent.read().m_GameObject.read().m_Components if parent.assets_file.objects[c.path_id].type.name == 'MeshRenderer')
    child_slots = tree(current.assets_file.objects[current_renderer.path_id])['m_Materials']
    parent_slots = tree(parent.assets_file.objects[parent_renderer.path_id])['m_Materials']
    check(child_slots == parent_slots, 'Wheel LOD uses exact original parent material slots: ' + name)
if args.full_wheel_lods:
    check(len(changed_wheel_refs) == 18, 'Exactly18 original wheel LOD references use the accurate full-detail mesh')
    details['Approved full wheel LOD reference changes'] = changed_wheel_refs
added_meshes = {n: rows for n, rows in new_meshes.items() if n not in old_meshes and not (n.endswith('_underframe') and n[:-11] in old_meshes)}
check(all(n.startswith(('5AT mainframe infill', '5AT leading frame infill', 'coupled ', 'leading ', 'BogieF ', 'BogieR ')) or n in {'coupled_pull_rods', 'leading_pull_rods', 'BogieF_pull_rods', 'BogieR_pull_rods'} for n in added_meshes), 'New mesh identities limited to requested infill and native tread brakes', sorted(added_meshes))
for name, rows in added_meshes.items():
    for obj in rows:
        h = MeshHandler(obj.read()); h.process()
        check(all(not getattr(h, 'm_UV'+str(i), None) for i in range(8)), 'New mesh requires no UV channels: ' + name)

# Explicitly confirm native theme mapping uses full material fingerprints above,
# not just identical canonical material names which could mask stale paints.
themes = [o for o in new.objects if o.type.name == 'MonoBehaviour' and classname(o) == 'PaintSubstitutions']
check({tree(o)['Paint'] for o in themes} == {'DVRT', 'DVRT_New'}, 'Exactly DVRT and DVRT_New native themes retained')
for obj in themes:
    d = tree(obj)
    check(len(d['Substitutions']) == 3, d['Paint'] + ' engine/tender/cab mapping retained')
    for row in d['Substitutions']:
        source = obj.assets_file.objects[row['Original']['m_PathID']]
        substitute = obj.assets_file.objects[row['Substitute']['m_PathID']]
        check(tree(source)['m_Name'] == tree(substitute)['m_Name'], d['Paint'] + ' canonical material names retained: ' + tree(source)['m_Name'])
        if d['Paint'] == 'DVRT':
            check(row['Original'] == row['Substitute'], 'DVRT keeps original dirty base: ' + tree(source)['m_Name'])

check((CAND / 'License/license.json').read_bytes() == (BASE / 'License/license.json').read_bytes(), '75,000 operating licence file retained')
info0 = json.loads((BASE / 'Info.json').read_text(encoding='utf-8-sig'))
info1 = json.loads((CAND / 'Info.json').read_text(encoding='utf-8-sig'))
check({k: v for k, v in info0.items() if k != 'Version'} == {k: v for k, v in info1.items() if k != 'Version'}, 'Pack metadata/dependencies/ID retained, no helper DLL')
check(info1['Version'] == '0.2.11', 'Candidate version0.2.11')
check(not list(CAND.rglob('*.dll')), 'No new DLL ships in native CCL pack')
check((CAND.parent / 'fitting_uv_layout.json').read_bytes() == (BASE.parent / 'fitting_uv_layout.json').read_bytes(), 'Published fitting UV layout assignment unchanged')
receipt = json.loads((BASE.parent / 'installation_receipt.json').read_text(encoding='utf-8-sig'))
for filename, expected in receipt['installedHashes'].items():
    check(sha(Path(receipt['destination']) / filename) == expected.lower(), 'Installed0.2.10 remains untouched: ' + filename)
check(sha(CAND / 'ccl_bundle') == initial_candidate_hash, 'Candidate bundle remains immutable during audit')

report = {'baseline': str(BASE), 'candidate': str(CAND), 'baselineBundleSHA256': sha(BASE / 'ccl_bundle'), 'candidateBundleSHA256': sha(CAND / 'ccl_bundle'),
          'checkCount': len(checks), 'failures': sum(not c['passed'] for c in checks), 'changedLegacyMeshes': changed,
          'newMeshCount': sum(len(x) for x in added_meshes.values()), 'checks': checks, 'details': details,
          'limits': 'Static serialized-data comparison. Does not prove live gameplay, native overheat execution, visual quality, swept clearance or new-mesh realism. Source join review is separate. Legacy visual topology is checked as removal-only, not independently re-classified per removed triangle.'}
(OUT / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
(OUT / 'checks.txt').write_text('\n'.join(('PASS ' if c['passed'] else 'FAIL ') + c['check'] for c in checks) + '\n' + f"Checks: {len(checks)}; failures: {report['failures']}\n", encoding='utf-8')
print(json.dumps({k: v for k, v in report.items() if k not in ('checks', 'details')}, indent=2))
for c in checks:
    if not c['passed']:
        print('FAIL', c['check'], details.get(c['check'], ''))
sys.exit(1 if report['failures'] else 0)
