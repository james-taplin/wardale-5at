"""Step 1: restore only approved original lever/grip MeshFilter references.

All original mesh assets already exist byte-exact in the frozen122 bundle.
No new mesh, material, texture, shader, control, collision or runtime code.
--delta applies the same guarded reference-only change onto a later paint stage.
"""
from pathlib import Path
import argparse,copy,hashlib,json,shutil,sys,zlib

R=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(R/'tools/asset_reader'))
sys.path.insert(0,str(R/'tools/artwork106'))
import UnityPy
from cab_geometry import ORIGINAL_LEVER_VISUALS

FROZEN_SHA='872df17d1e3b63ec2281c5c3393a9623ae66974f505e9f95e1893ae88b44f95b'
BASELINE_SHA='f68bee6b69e6e79513b8b0b524293a8fed92c63349033e20aa2eedab587efa08'
BASELINE=R/'build_out/release101_beta/Wardale 5AT'
FROZEN=R/'build_out/artwork122_dark_reflectors/Wardale 5AT'
sha_bytes=lambda b:hashlib.sha256(b).hexdigest()
sha_file=lambda p:sha_bytes(Path(p).read_bytes())

def load(package):
    env=UnityPy.load(str(package/'ccl_bundle'));objects={x.path_id:x for x in env.objects};cache={}
    def tree(i):
        if i not in cache:cache[i]=objects[i].read_typetree()
        return cache[i]
    gos={i:tree(i)for i,x in objects.items()if x.type.name=='GameObject'}
    trs={tree(i)['m_GameObject']['m_PathID']:i for i,x in objects.items()if x.type.name=='Transform'}
    def path(g):
        parent=tree(trs[g])['m_Father']['m_PathID']
        return (path(tree(parent)['m_GameObject']['m_PathID'])+'/'if parent else '')+gos[g]['m_Name']
    return env,objects,tree,gos,path

def control_name(path):
    return next((s[8:]for s in path.split('/')if s.startswith('Control ')and s[8:]in ORIGINAL_LEVER_VISUALS),None)

def walk_refs(value,path=''):
    if isinstance(value,dict):
        if set(value)=={'m_FileID','m_PathID'}:yield path,value
        else:
            for key,item in value.items():yield from walk_refs(item,path+'.'+key)
    elif isinstance(value,(list,tuple)):
        for index,item in enumerate(value):yield from walk_refs(item,path+'['+str(index)+']')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,default=FROZEN)
    p.add_argument('--out',type=Path,default=R/'build_out/artwork124_controls_recovery')
    p.add_argument('--delta',type=Path,help='Apply an existing recovery-delta.json onto a compatible later paint package')
    a=p.parse_args();assert not a.out.exists(),'Refuse to overwrite an existing staging output'
    source_sha=sha_file(a.source/'ccl_bundle')
    if not a.delta:assert source_sha==FROZEN_SHA,('Default recovery requires frozen122',source_sha)
    env,objects,tree,gos,path=load(a.source)
    before={i:sha_bytes(x.get_raw_data())for i,x in objects.items()}
    baseline_env,baseline_objects,baseline_tree,baseline_gos,baseline_path=load(BASELINE)
    baseline_sha=sha_file(BASELINE/'ccl_bundle')
    assert baseline_sha==BASELINE_SHA,('Release101 baseline provenance differs',baseline_sha)
    protected=json.loads((R/'reference/cp106_artwork/cab/protected-control-baseline.json').read_text())['objects']
    for item in protected:assert before[item['id']]==item['sha256'],('Interaction precondition differs',item)

    rows=[]
    if a.delta:
        previous=json.loads(a.delta.read_text());assert set(previous['controls'])==set(ORIGINAL_LEVER_VISUALS)
        assert previous['baseline_sha256']==baseline_sha
        proposed=previous['changes']
    else:
        proposed=[]
        for fid,obj in baseline_objects.items():
            if obj.type.name!='MeshFilter':continue
            old=baseline_tree(fid);g=old['m_GameObject']['m_PathID'];name=control_name(baseline_path(g))
            if name is None:continue
            current=tree(fid)
            assert current['m_GameObject']==old['m_GameObject']
            proposed.append(dict(control=name,path=baseline_path(g),mesh_filter_id=fid,
                before_mesh=copy.deepcopy(current['m_Mesh']),after_mesh=copy.deepcopy(old['m_Mesh']),
                before_object_sha256=before[fid],restored_mesh_sha256=sha_bytes(baseline_objects[old['m_Mesh']['m_PathID']].get_raw_data())))
        assert len(proposed)==42,('Unexpected authored normal/exploded/LOD coverage',len(proposed))
    expected_filters={fid for fid,obj in baseline_objects.items()if obj.type.name=='MeshFilter' and control_name(baseline_path(baseline_tree(fid)['m_GameObject']['m_PathID']))is not None}
    assert len(proposed)==42 and len({x['mesh_filter_id']for x in proposed})==42
    assert {x['mesh_filter_id']for x in proposed}==expected_filters,'Delta does not cover exactly the approved original lever visual uses'
    changed=set();selected_gos=set();selected_renderers=set()
    for row in proposed:
        fid=row['mesh_filter_id'];current=copy.deepcopy(tree(fid));assert objects[fid].type.name=='MeshFilter'
        assert control_name(path(current['m_GameObject']['m_PathID']))==row['control']
        assert current['m_Mesh']==row['before_mesh']or current['m_Mesh']==row['after_mesh'],('Unexpected newer control mesh; refusing to overwrite',row)
        if current['m_Mesh']!=row['after_mesh']:assert before[fid]==row['before_object_sha256'],('MeshFilter precondition differs',fid)
        restored=row['after_mesh'];assert restored['m_FileID']==0
        mid=restored['m_PathID'];assert mid in objects and objects[mid].type.name=='Mesh'
        assert before[mid]==row['restored_mesh_sha256']==sha_bytes(baseline_objects[mid].get_raw_data()),('Original retained mesh differs',mid)
        original=baseline_tree(fid);assert original['m_Mesh']==restored
        # Reusing the complete original asset retains UV0, private AO UVs,
        # normals/tangents and material-submesh ordering, rather than remapping.
        old_mesh=baseline_tree(mid);g=current['m_GameObject']['m_PathID'];selected_gos.add(g)
        renderers=[c['component']['m_PathID']for c in gos[g]['m_Component']if objects[c['component']['m_PathID']].type.name=='MeshRenderer']
        assert len(renderers)==1,('Unexpected control renderer arrangement',row)
        selected_renderers.update(renderers)
        assert len(tree(renderers[0])['m_Materials'])>=len(old_mesh['m_SubMeshes'])
        expected=copy.deepcopy(current);expected['m_Mesh']=restored
        if current!=expected:objects[fid].save_typetree(expected);changed.add(fid)
        outrow=copy.deepcopy(row);outrow['current_source_object_sha256']=before[fid];rows.append(outrow)

    # Damage/body-material states address the existing renderers and GOs.
    # Their IDs, material slots and every serialized state definition stay exact.
    state_refs=[];target_ids=selected_gos|selected_renderers|{x['mesh_filter_id']for x in rows}|{x['before_mesh']['m_PathID']for x in rows}
    for i,obj in objects.items():
        if obj.type.name!='MonoBehaviour':continue
        v=tree(i);script=v.get('m_Script',{}).get('m_PathID',0);cls=tree(script).get('m_ClassName','')if script else ''
        refs=[dict(field=field,path_id=ref['m_PathID'])for field,ref in walk_refs(v)if ref['m_FileID']==0 and ref['m_PathID']in target_ids and field!='.m_GameObject']
        if refs:state_refs.append(dict(id=i,cls=cls,references=refs,source_sha256=before[i]))

    package=a.out/'Wardale 5AT';shutil.copytree(a.source,package)
    output=package/'ccl_bundle';output.write_bytes(next(iter(env.files.values())).save(packer=(67,65)))
    check_env,check,check_tree,_,_=load(package)
    assert set(check)==set(objects),'Object identity set changed'
    for i,obj in check.items():
        if i not in changed:assert sha_bytes(obj.get_raw_data())==before[i],('Unexpected nonvisual delta',i,obj.type.name)
    for row in rows:
        fid=row['mesh_filter_id'];actual=check_tree(fid);expected=copy.deepcopy(tree(fid));expected['m_Mesh']=row['after_mesh'];assert actual==expected
        row['after_object_sha256']=sha_bytes(check[fid].get_raw_data())
    for item in protected:assert sha_bytes(check[item['id']].get_raw_data())==item['sha256']
    for item in state_refs:assert sha_bytes(check[item['id']].get_raw_data())==item['source_sha256']
    crc=0
    for f in next(iter(check_env.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader')else f.bytes,crc)
    coverage={name:[dict(mesh_filter_id=x['mesh_filter_id'],path=x['path'],original_mesh_id=x['after_mesh']['m_PathID'])for x in rows if x['control']==name]for name in sorted(ORIGINAL_LEVER_VISUALS)}
    assert all(len(items)==6 for items in coverage.values())
    delta=dict(version=1,controls=sorted(ORIGINAL_LEVER_VISUALS),frozen122_sha256=FROZEN_SHA,baseline=str(BASELINE),baseline_sha256=baseline_sha,changes=rows)
    (a.out/'recovery-delta.json').write_text(json.dumps(delta,indent=2)+'\n')
    receipt=dict(status='step1_visual_reference_recovery_exported_and_reloaded_requires_root_visual_review',source=str(a.source),source_sha256=source_sha,
        candidate=str(output),candidate_sha256=sha_file(output),candidate_crc=crc,changed_ids=sorted(changed),changed_object_type='MeshFilter only',added_ids=[],removed_ids=[],
        controls=coverage,retained_release101_meshes_byte_exact=True,protected_interaction_objects_exact=len(protected),
        all_other_objects_byte_exact=True,accepted_handwheels_cubby_geometry_materials_textures_shaders_unchanged=True,
        original_complete_mesh_uv_normal_tangent_submesh_contract_reused=True,state_material_and_deformation_referrers_preserved=state_refs,
        canonical_generation_policy='cab_geometry.ORIGINAL_LEVER_VISUALS excludes recovered group from blanket bevel',
        integration='Re-run this script --delta <recovery-delta.json> --source <root paint package> --out <fresh combined stage>; guarded MeshFilter-reference changes only',
        not_done=['No Unity launch or visual comparison by this script','No installation or final release ZIP','No control tuning or physics changes'])
    (a.out/'recovery-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    assert sha_file(a.source/'ccl_bundle')==source_sha
    print(json.dumps({k:receipt[k]for k in ['status','candidate','candidate_sha256','candidate_crc','changed_ids','protected_interaction_objects_exact']},indent=2))

if __name__=='__main__':main()
