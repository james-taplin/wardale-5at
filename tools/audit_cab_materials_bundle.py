"""Verify the cab bundle and compare preserved geometry/functional art to UV1."""
from pathlib import Path
import sys,json,hashlib,collections
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/asset_reader'))
import UnityPy
OUT=ROOT/'build_out/test20_cab_materials'
ART=ROOT/'renders/cab_materials_v1'
old_path=ROOT/'build_out/test19_paint_uv/PROTO 5AT/ccl_bundle'
new_path=OUT/'PROTO 5AT/ccl_bundle'
old,new=UnityPy.load(str(old_path)),UnityPy.load(str(new_path))
checks=[]
def check(ok,message):
    checks.append(dict(passed=bool(ok),check=message))
    if not ok:print('FAIL',message)
def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),default=lambda x:hashlib.sha256(bytes(x)).hexdigest()).encode()).hexdigest()
def assets(env,kind):
    result=collections.defaultdict(list)
    for obj in env.objects:
        if obj.type.name!=kind:continue
        d=obj.read_typetree();result[d['m_Name']].append((d,obj))
    return result
old_mesh,new_mesh=assets(old,'Mesh'),assets(new,'Mesh')
check(set(old_mesh)==set(new_mesh),'Mesh names preserved from locked UV candidate')
fields=('m_SubMeshes','m_VertexData','m_IndexBuffer','m_IndexFormat','m_LocalAABB','m_BindPose','m_CompressedMesh','m_Shapes')
for name,group in old_mesh.items():
    before=sorted(digest({k:d.get(k) for k in fields}) for d,o in group)
    after=sorted(digest({k:d.get(k) for k in fields}) for d,o in new_mesh.get(name,[]))
    check(before==after,'Geometry, normals, tangents and UVs preserved: '+name)

old_tex,new_tex=assets(old,'Texture2D'),assets(new,'Texture2D')
changed={f'5AT_{atlas}_{mode}' for atlas in ('cab','engine') for mode in ('albedo','metallic','normal')}
for name,group in old_tex.items():
    if name in changed:continue
    # Decoded pixels verify protected art, independent of bundle compression.
    before=sorted(hashlib.sha256(o.read().image.tobytes()).hexdigest() for d,o in group)
    after=sorted(hashlib.sha256(o.read().image.tobytes()).hexdigest() for d,o in new_tex.get(name,[]))
    check(before==after,'Protected texture unchanged: '+name)
for atlas in ('cab','engine','tender'):
    for mode in ('albedo','metallic','normal'):
        name=f'5AT_{atlas}_{mode}'
        check(name in new_tex and all(d['m_Width']==4096 and d['m_Height']==4096 for d,o in new_tex[name]),name+' exported at 4K')
for name,size in (('5AT_cab_microdetail',1024),('5AT_cab_detail_mask',4096)):
    check(name in new_tex and new_tex[name][0][0]['m_Width']==size,name+' exported and correctly sized')
for name in new_tex:
    check(not name.endswith('_2K'),'Optional preview texture not shipped in 4K bundle: '+name)

materials=assets(new,'Material')
cab,obj=materials['5AT_cab_surface'][0];props=cab['m_SavedProperties']
floats=dict(props['m_Floats']);textures=dict(props['m_TexEnvs'])
check(abs(floats.get('_SmoothnessLimit',0)-.85)<1e-5,'Cab smoothness limit serialized as .85')
check(abs(floats.get('_CabDetailScale',0)-6.25)<1e-5,'Cab detail world scale serialized as 0.16 metre tile')
for prop,name in (('_CabDetailMask','5AT_cab_detail_mask'),('_CabMicrodetail','5AT_cab_microdetail')):
    link=textures.get(prop,{}).get('m_Texture',{})
    target=obj.assets_file.objects.get(link.get('m_PathID',0))
    check(target is not None and target.read().m_Name==name,prop+' references intended data texture')
instrument=materials['5AT_instruments'][0][0]
check(abs(dict(instrument['m_SavedProperties']['m_Floats']).get('_SmoothnessLimit',0)-.28)<1e-5,'Instrument material retains .28 smoothness limit')

def component_counts(env):
    counts=collections.Counter()
    for obj in env.objects:
        if obj.type.name!='MonoBehaviour':continue
        try:counts[obj.read().m_Script.read().m_ClassName]+=1
        except Exception:pass
    return counts
old_components,new_components=component_counts(old),component_counts(new)
component_delta=dict(added=dict(new_components-old_components),removed=dict(old_components-new_components))
# James authorized the concurrent controls chat to replace the buzzer axis
# with a latching toggle. Keep this explicit rather than silently ignoring it.
expected_delta=dict(added={'ToggleSwitchProxy':1,'ToggleSwitchUseKeyboardInputProxy':1},
                    removed={'LeverProxy':1,'MouseScrollKeyboardInputProxy':1})
check(component_delta==expected_delta,'Concurrent buzzer delta is limited to the specified native toggle/input replacement')
info=json.loads((OUT/'PROTO 5AT/Info.json').read_text(encoding='utf-8-sig'))
check(info['Version']=='0.1.20' and info['Requirements']==['DVCustomCarLoader'],'Combined 0.1.20 candidate retains CCL-only dependency')
result=dict(source_bundle_sha256=hashlib.sha256(old_path.read_bytes()).hexdigest(),bundle_sha256=hashlib.sha256(new_path.read_bytes()).hexdigest(),
            checks=checks,failures=sum(not c['passed'] for c in checks),game_validation='Pending',
            component_delta=component_delta,version=info['Version'],
            concurrent_changes='Lighting and latching buzzer changes belong to the controls chat; gameplay acceptance is separate from cab art validation.')
(OUT/'cab_materials_export_audit.json').write_text(json.dumps(result,indent=2))
print(len(checks),'cab bundle checks;',result['failures'],'failures')
sys.exit(bool(result['failures']))
