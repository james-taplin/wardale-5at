"""Read exported 0.9.8 assets; verify protected geometry/art from 0.9.7."""
from pathlib import Path
import collections,json,sys,re
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'tools/audit_builtin094.py').read_text()
exec(compile(source[:source.index('b=Bundle(a.baseline)')],'bundle_helpers','exec'))
before,after=Bundle(a.baseline),Bundle(a.candidate)
results=[]
def record(ok,label,**details):results.append(dict(passed=bool(ok),check=label,**details))
for kind in ('Texture2D','AnimationClip','AnimatorController','Avatar','Shader'):
    left,right=before.inventory(kind),after.inventory(kind)
    record(left==right,kind+' assets preserved',removed=sum((left-right).values()),added=sum((right-left).values()))
def mesh_inventory(bundle):
    result=collections.defaultdict(collections.Counter)
    for obj in bundle.env.objects:
        if obj.type.name!='Mesh':continue
        tree=bundle.tree(obj.path_id);name=tree.get('m_Name','')
        if name.startswith('damage_mesh_'):continue # native state partitions include changed label art
        result[name][digest(bundle.norm(tree))]+=1
    return result
left,right=mesh_inventory(before),mesh_inventory(after)
for name,values in left.items():
    if 'cab_instrument_art' in name:continue # six superseded plaque triangles only
    record(values==right.get(name,{}),'protected mesh: '+name)
for name in right.keys()-left.keys():
    record('cab_instrument_art' in name or name.startswith('burner_plaque_'), 'declared new mesh: '+name)
def customization(bundle):
    rows=[]
    for obj in bundle.env.objects:
        if obj.type.name!='MonoBehaviour':continue
        tree=bundle.tree(obj.path_id)
        cls=bundle.tree(tree['m_Script']['m_PathID'])['m_ClassName']
        if cls in ('CustomizationPlacementMeshesProxy','TrainCarCustomizationProxy'):
            rows.append(digest(bundle.norm(tree)))
    return collections.Counter(rows)
record(customization(before)==customization(after),'native gadget configuration and mounting mesh references preserved')
pack=a.candidate.parent
info=json.loads((pack/'Info.json').read_text())
record(info['Version']=='0.9.8' and info['Id']=='PROTO5AT','canonical 0.9.8 UMM identity')
record(info['Requirements']==['DVCustomCarLoader','DVCustomLicenses'],'existing dependencies retained')
record(sha((pack/'Wardale5ATPaints.dll').read_bytes())==sha((ROOT/'runtime/build098/Wardale5ATPaints.dll').read_bytes()),'candidate contains current burner/paint runtime')
record(not list(pack.rglob('*.zip')),'no nested ZIPs or final ZIP in test payload')
report=dict(baseline=str(a.baseline),candidate=str(a.candidate),candidate_sha256=sha(a.candidate.read_bytes()),checks=len(results),failures=sum(not r['passed'] for r in results),results=results)
a.out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ('checks','failures','candidate_sha256')}))
for row in results:
    if not row['passed']:print(json.dumps(row))
sys.exit(bool(report['failures']))
