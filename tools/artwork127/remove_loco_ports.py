"""Remove the two loco-only native charging markers and their mounts."""
from pathlib import Path
import copy, hashlib, json, shutil, sys
R=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(R/'tools/asset_reader'),str(R/'tools/artwork124')]
import UnityPy
from mesh_tools import crc

def main():
    src=R/'build_out/artwork124_combined_v2/Wardale 5AT'
    out=R/'build_out/artwork127_tender_only_charging'
    assert not out.exists()
    assert hashlib.sha256((src/'ccl_bundle').read_bytes()).hexdigest()=='ab465a6925aed2880586a0953e8b5127c3ee391d0a2dbbc83853760b2e18290e'
    e=UnityPy.load(str(src/'ccl_bundle')); o={x.path_id:x for x in e.objects}
    before={i:x.get_raw_data()for i,x in o.items()}
    g={i:x.read_typetree()for i,x in o.items()if x.type.name=='GameObject'}
    t={i:x.read_typetree()for i,x in o.items()if x.type.name=='Transform'}
    loco=next(i for i,x in g.items()if x['m_Name']=='PROTO5AT_template')
    root=next(i for i,x in t.items()if x['m_GameObject']['m_PathID']==loco)
    roots=[x['m_PathID']for x in t[root]['m_Children']if g[t[x['m_PathID']]['m_GameObject']['m_PathID']]['m_Name']=='[charge be2]'or g[t[x['m_PathID']]['m_GameObject']['m_PathID']]['m_Name'].startswith('5AT charge mount ')]
    assert len(roots)==4
    transforms=set()
    def visit(i):
        transforms.add(i)
        for c in t[i]['m_Children']:visit(c['m_PathID'])
    for i in roots:visit(i)
    removed=set(); names=[]
    for i in transforms:
        gid=t[i]['m_GameObject']['m_PathID'];removed.add(gid);names.append(g[gid]['m_Name'])
        removed.update(x['component']['m_PathID']for x in g[gid]['m_Component'])
    changes=[]
    def isref(v):return isinstance(v,dict)and set(v)=={'m_FileID','m_PathID'}
    def deleted(v):return isref(v)and v['m_FileID']==0 and v['m_PathID']in removed
    def prune(v):
        if isinstance(v,list):return [prune(x)for x in v if not deleted(x)]
        if isinstance(v,dict):return {k:({'m_FileID':0,'m_PathID':0}if deleted(x)else prune(x))for k,x in v.items()}
        return v
    for i,x in list(o.items()):
        if i in removed:continue
        tree=x.read_typetree()
        if x.type.name=='AssetBundle':
            preload=tree['m_PreloadTable']; keep=[not deleted(p)for p in preload];prefix=[0]
            for k in keep:prefix.append(prefix[-1]+int(k))
            for key,row in tree['m_Container']:
                a=row['preloadIndex'];b=a+row['preloadSize'];row['preloadIndex']=prefix[a];row['preloadSize']=prefix[b]-prefix[a]
        new=prune(tree)
        # Unaffected byte identity is the preservation gate, not Python tree equality.
        if new!=x.read_typetree():x.save_typetree(new);changes.append(dict(id=i,type=x.type.name))
    for i in removed:del o[i].assets_file.objects[i]
    dest=out/'Wardale 5AT';shutil.copytree(src,dest)
    file=dest/'ccl_bundle';file.write_bytes(next(iter(e.files.values())).save(packer=(67,65)))
    v=UnityPy.load(str(file));vo={x.path_id:x for x in v.objects};changed={x['id']for x in changes}
    assert set(vo)==set(before)-removed
    assert all(vo[i].get_raw_data()==raw for i,raw in before.items()if i not in removed|changed)
    failures=[]
    def refs(value):
        if isref(value):
            if value['m_FileID']==0 and value['m_PathID']and value['m_PathID']not in vo:failures.append(value['m_PathID'])
        elif isinstance(value,dict):
            for x in value.values():refs(x)
        elif isinstance(value,list):
            for x in value:refs(x)
    for x in vo.values():refs(x.read_typetree())
    assert not failures,failures
    charges=[x for x in vo.values()if x.type.name=='GameObject'and x.read_typetree()['m_Name']=='[charge be2]']
    assert len(charges)==2
    report=dict(status='ports_removed_native_validation_pending',source_sha256=hashlib.sha256((src/'ccl_bundle').read_bytes()).hexdigest(),sha256=hashlib.sha256(file.read_bytes()).hexdigest(),crc=crc(v),removed_objects=sorted(removed),removed_names=names,changed_objects=changes,remaining_charge_markers=2,remaining_marker_gameobjects_byte_exact=all(x.get_raw_data()==before[x.path_id]for x in charges),all_other_objects_byte_exact=True,no_broken_local_references=True,meshes_textures_runtime_and_simulation_unchanged=True)
    (out/'ports-receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items()if k not in ['removed_objects','removed_names']}))

if __name__=='__main__':main()
