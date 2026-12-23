"""Verify that adding native gadget surfaces preserves existing runtime data."""
from pathlib import Path
import collections,json,sys
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'tools/audit_builtin094.py').read_text()
exec(compile(source[:source.index('b=Bundle(a.baseline)')],'bundle_helpers','exec'))
before,after=Bundle(a.baseline),Bundle(a.candidate)
classes={'CustomizationPlacementMeshesProxy','TrainCarCustomizationProxy'}
def gadget_go(bundle,go):
    return bool(go) and '/[Gadget mounting surfaces]@' in bundle.pathgo(go)
def class_name(bundle,tree):return bundle.tree(tree['m_Script']['m_PathID'])['m_ClassName']
def inventory(bundle,kind):
    rows=collections.Counter()
    for obj in bundle.env.objects:
        if obj.type.name!=kind:continue
        tree=bundle.tree(obj.path_id)
        go=obj.path_id if kind=='GameObject' else bundle.goid(obj.path_id)
        if gadget_go(bundle,go):continue
        if kind=='Mesh' and tree.get('m_Name','').startswith('Gadget_'):continue
        if kind=='MonoBehaviour' and class_name(bundle,tree) in classes:continue
        if kind=='MonoScript' and tree['m_ClassName'] in classes:continue
        if kind=='GameObject':
            tree=dict(tree);tree['m_Component']=[c for c in tree['m_Component'] if not(bundle.objects[c['component']['m_PathID']].type.name=='MonoBehaviour' and class_name(bundle,bundle.tree(c['component']['m_PathID'])) in classes)]
        if kind=='Transform':
            tree=dict(tree);tree['m_Children']=[c for c in tree['m_Children'] if not gadget_go(bundle,bundle.goid(c['m_PathID']))]
        value=bundle.norm(tree)
        if kind=='Mesh' and tree.get('m_Name','').startswith('damage_mesh_'):value['m_Name']='damage_mesh_generated_GUID'
        if kind=='Texture2D':value=bundle.norm(tree);value['image_data_hash']=sha(obj.read().get_image_data())
        rows[digest(value)]+=1
    return rows
results=[]
for kind in sorted({o.type.name for o in before.env.objects}|{o.type.name for o in after.env.objects}):
    if kind=='AssetBundle':continue
    left,right=inventory(before,kind),inventory(after,kind)
    results.append(dict(kind=kind,passed=left==right,removed=sum((left-right).values()),added=sum((right-left).values())))
proxies=[after.tree(o.path_id) for o in after.env.objects if o.type.name=='MonoBehaviour' and class_name(after,after.tree(o.path_id)) in classes]
cubby='release097_cubby' in str(a.candidate)
exterior=cubby or 'release097_exterior_gadgets' in str(a.candidate)
results.append(dict(kind='exact native customization proxy count',passed=len(proxies)==(4 if exterior else 2)))
for proxy in proxies:
    cls=class_name(after,proxy)
    if cls=='CustomizationPlacementMeshesProxy':
        refs=proxy['collisionMeshes'];results.append(dict(kind='non-null exported placement meshes; automatic interior collider reuse disabled',passed=(len(refs)>0 if exterior else len(refs)==7) and all(r['m_PathID'] in after.objects for r in refs) and not proxy['generateFromTrainInteriorCols']))
    else:
        ports=json.loads(proxy['_json'])
        correct=(proxy['electronicsFuseID']=='fiveATFuse.MAIN' and len(ports)==7 and all(p['readOnly'] for p in ports)) or (exterior and proxy['electronicsFuseID']=='fiveATLightFuse.POWER' and ports==[])
        results.append(dict(kind='existing MAIN or tender lighting circuit; explicit serialized ports',passed=correct))
if exterior:
    old_patches={before.tree(o.path_id)['m_Name']:before.norm(before.tree(o.path_id)) for o in before.env.objects if o.type.name=='Mesh' and before.tree(o.path_id)['m_Name'].startswith('Gadget_')}
    new_patches={after.tree(o.path_id)['m_Name']:after.norm(after.tree(o.path_id)) for o in after.env.objects if o.type.name=='Mesh' and after.tree(o.path_id)['m_Name'].startswith('Gadget_')}
    count=26 if cubby else 7
    results.append(dict(kind=f'all {count} previous mounting meshes unchanged',passed=len(old_patches)==count and all(new_patches.get(k)==v for k,v in old_patches.items())))
pack=a.candidate.parent;previous=a.baseline.parent
for file in previous.rglob('*'):
    if not file.is_file() or file.name in ('ccl_bundle','README.txt','CHANGELOG.txt',previous.name) or file.suffix=='.manifest':continue
    target=pack/file.relative_to(previous)
    results.append(dict(kind='unchanged companion file '+file.relative_to(previous).as_posix(),passed=target.exists() and target.read_bytes()==file.read_bytes()))
report=dict(baseline=str(a.baseline),candidate=str(a.candidate),candidate_sha256=sha(a.candidate.read_bytes()),checks=len(results),failures=sum(not r['passed'] for r in results),results=results)
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(dict(checks=report['checks'],failures=report['failures'],failed=[r for r in results if not r['passed']]),indent=2));sys.exit(bool(report['failures']))
