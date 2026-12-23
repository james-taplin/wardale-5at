"""Bounded native mesh derivative of the frozen accepted 1.0.1-beta bundle.

Part 1 geometry staging only. Fresh AO, textures and paint UVs are deferred.
"""
from pathlib import Path
import argparse, copy, hashlib, json, shutil, sys, zlib
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'tools/asset_reader'), str(ROOT/'tools/ao100')]
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler

FROZEN = 'f68bee6b69e6e79513b8b0b524293a8fed92c63349033e20aa2eedab587efa08'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
ref = lambda i: dict(m_FileID=0, m_PathID=i)


def mesh_tree(obj):
    tree = copy.deepcopy(obj.read_typetree())
    handler = MeshHandler(obj.read()); handler.process()
    if tree.get('m_StreamData', {}).get('size', 0):
        raw = bytes(handler.src.m_VertexData.m_DataSize)
        assert len(raw) == tree['m_StreamData']['size']
        tree['m_VertexData']['m_DataSize'] = raw
        tree['m_StreamData'] = dict(offset=0, size=0, path='')
    return tree, handler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--geometry', type=Path, default=ROOT/'reference/cp106_artwork/geometry')
    parser.add_argument('--out', type=Path, default=ROOT/'build_out/artwork106_geometry')
    args = parser.parse_args()
    source = ROOT/'build_out/release101_beta/Wardale 5AT'
    baseline = source/'ccl_bundle'
    assert sha(baseline) == FROZEN
    plan_path = args.geometry/'geometry-manifest.json'
    plan = json.loads(plan_path.read_text(encoding='utf-8-sig'))
    assert plan['baseline_sha256'] == FROZEN and plan['status'].startswith('geometry_exported')
    if plan.get('lamp_mounts'):
        for metal in [False,True]:
            rows=[r for r in plan.get('lamp_cheek_meshes',[]) if ('bezel' in r['support_mesh_name'].lower())==metal]
            assert sorted(r['lod']for r in rows)==[0,1,2],('Final optical surface export incomplete',metal)
        assert {'lamp_F_head_white_L','lamp_F_head_white_R','lamp_F_marker_white_L','lamp_F_marker_white_R'}<={r['name']for r in plan['lamp_mounts']}
    assert not args.out.exists(), 'Never overwrite a prior staging result'
    support_path = args.geometry/'artwork106_geometry_support'
    support = UnityPy.load(str(support_path))
    supports = {o.read_typetree()['m_Name']: o for o in support.objects if o.type.name == 'Mesh'}
    extra_supports={}
    def support_mesh(row):
        file=row.get('support_bundle_path')
        if not file:return supports[row['support_mesh_name']]
        if file not in extra_supports:
            bundle=UnityPy.load(file)
            extra_supports[file]={o.read_typetree()['m_Name']:o for o in bundle.objects if o.type.name=='Mesh'}
        return extra_supports[file][row['support_mesh_name']]
    env = UnityPy.load(str(baseline)); objects = {o.path_id:o for o in env.objects}
    before = {i:o.get_raw_data() for i,o in objects.items()}
    trees = {}; changed = set(); added = []; proofs = []
    def tree(i):
        if i not in trees: trees[i] = objects[i].read_typetree()
        return trees[i]
    def save(i, value):
        objects[i].save_typetree(value); trees[i] = value; changed.add(i)
    def new(label, template, value):
        i = int.from_bytes(hashlib.sha256(('5AT/artwork106/'+label).encode()).digest()[:8], 'little', signed=True)
        assert i and i not in objects
        obj = copy.copy(template); obj.path_id=i; obj.data=None; obj.save_typetree(value)
        obj.assets_file=next(iter(objects.values())).assets_file; obj.assets_file.objects[i]=obj
        objects[i]=obj; trees[i]=value; added.append(i)
        return i
    collision_ids = {tree(i)['m_Mesh']['m_PathID'] for i,o in objects.items() if o.type.name=='MeshCollider'}
    permitted_exterior_collision_meshes={-955650494949873003:'fairing_valance',932982844613346071:'front_lamps'}
    for row in plan['meshes']:
        i = row['source_mesh_id']
        if i in collision_ids:assert permitted_exterior_collision_meshes.get(i)==row['part'],('Undeclared collision-source edit',i)
        replacement, after = mesh_tree(support_mesh(row))
        _, old = mesh_tree(objects[i]); sources=np.asarray(row['source_vertex_indices'],dtype=int)
        assert len(sources) == len(after.m_Vertices)
        for attr in ['m_UV0','m_UV1']:
            a=getattr(old,attr,None); b=getattr(after,attr,None)
            if a:
                valid=sources>=0
                av=np.asarray(a);bv=np.asarray(b)
                assert b and bv.shape[1]>=av.shape[1] and np.array_equal(av[sources[valid]],bv[valid,:av.shape[1]]), (i,attr)
                # Unity promotes UV0 to Vector4 during clipped-vertex export.
                # Permit only neutral zero padding; every original component
                # remains exact, including the original detail-UV contract.
                assert not bv[:,av.shape[1]:].size or np.count_nonzero(bv[:,av.shape[1]:])==0,(i,attr,'nonzero extra UV components')
            else: assert not b, (i,attr)
        for attr in ['m_Vertices','m_Normals','m_Tangents']+[f'm_UV{k}' for k in range(8)]:
            a=getattr(after,attr,None)
            if a: assert np.isfinite(np.asarray(a)).all(), (i,attr)
        replacement['m_Name']=tree(i)['m_Name']+'_artwork106'
        save(i,replacement)
        proofs.append(dict(mesh_id=i,part=row['part'],lod=row['lod'],
            source_vertices=len(old.m_Vertices),output_vertices=len(after.m_Vertices),
            retained_paint_uv0_uv1_exact_by_source_indices=True,
            new_interpolated_vertices=int((sources<0).sum()),not_a_collision_source=i not in collision_ids,
            intentional_exterior_surface_collision_match=i in collision_ids))

    # New small hardware uses native exterior steel and native LOD/destruction paths.
    root_go=-5631776437218350542; root_tr=-1828088806296957674; lod_id=-4922783308868725100
    steel=-155072251066599952; burnt=5998168523384725044; handler_id=8773061129404252314
    template_renderer=-6557654108924964556
    template_go=tree(template_renderer)['m_GameObject']['m_PathID']
    components=[p['component']['m_PathID'] for p in tree(template_go)['m_Component']]
    template_tr=next(i for i in components if objects[i].type.name=='Transform')
    template_mf=next(i for i in components if objects[i].type.name=='MeshFilter')
    mesh_template=next(o for o in objects.values() if o.type.name=='Mesh')
    root=copy.deepcopy(tree(root_tr)); lod=copy.deepcopy(tree(lod_id))
    explosion=copy.deepcopy(tree(handler_id)); group=next(g for g in explosion['materialSwaps'] if g['swapMaterial']['m_PathID']==burnt)
    hardware_records=[]
    for level in range(3):
        label='heater_hardware_LOD'+str(level)
        description=next((r for r in plan.get('hardware_meshes',[]) if r['lod']==level),None)
        support_name=description['support_mesh_name'] if description else plan['hardware_mesh_name']
        hardware, hardware_handler=mesh_tree(supports[support_name])
        h=copy.deepcopy(hardware); h['m_Name']='Artwork106_'+label
        mid=new(label+'/mesh',mesh_template,h)
        go=copy.deepcopy(tree(template_go)); go['m_Name']='Artwork106 heater hardware LOD'+str(level);go['m_Component']=[]
        gid=new(label+'/go',objects[template_go],go)
        tr=copy.deepcopy(tree(template_tr));tr.update(m_GameObject=ref(gid),m_Father=ref(root_tr),m_Children=[],
            m_LocalPosition=dict(x=0.,y=0.,z=0.),m_LocalRotation=dict(x=0.,y=0.,z=0.,w=1.),m_LocalScale=dict(x=1.,y=1.,z=1.))
        tid=new(label+'/transform',objects[template_tr],tr)
        mf=copy.deepcopy(tree(template_mf));mf.update(m_GameObject=ref(gid),m_Mesh=ref(mid))
        fid=new(label+'/filter',objects[template_mf],mf)
        mr=copy.deepcopy(tree(template_renderer));mr.update(m_GameObject=ref(gid),m_Materials=[ref(steel)])
        rid=new(label+'/renderer',objects[template_renderer],mr)
        go['m_Component']=[dict(component=ref(i)) for i in [tid,fid,rid]];objects[gid].save_typetree(go);trees[gid]=go
        root['m_Children'].append(ref(tid));lod['m_LODs'][level]['renderers'].append(dict(renderer=ref(rid)))
        group['affectedGameObjects'].append(ref(gid))
        hardware_records.append(dict(lod=level,go=gid,mesh_id=mid,renderer_id=rid,
            triangles=sum(np.asarray(p).size//3 for p in hardware_handler.get_triangles()),
            features=description.get('features',[]) if description else ['initial heater mounts']))
    # Part 1 is geometry only. These new fairings deliberately have no paint UVs;
    # use a clearly provisional flat finish, without generating or altering maps.
    casing_records=[]
    if plan.get('casing_meshes'):
        body_material=next(i for i,o in objects.items() if o.type.name=='Material' and tree(i)['m_Name']=='5AT_engine_surface')
        flat=copy.deepcopy(tree(body_material));flat['m_Name']='Artwork106 casing provisional flat finish'
        flat['m_ShaderKeywords']=' '.join(k for k in flat['m_ShaderKeywords'].split() if k not in {'_NORMALMAP','_METALLICGLOSSMAP','_DETAIL_MULX2'})
        for name,value in flat['m_SavedProperties']['m_TexEnvs']:
            if name!='_GeometryAOMap':value['m_Texture']=ref(0)
        colors=flat['m_SavedProperties']['m_Colors']
        colors[:]=[(name,dict(r=.055,g=.09,b=.21,a=1.) if name=='_Color' else value) for name,value in colors]
        floats=flat['m_SavedProperties']['m_Floats']
        floats[:]=[(name,0. if name in {'_BumpScale','_DetailNormalMapScale','_GeometryAOStrength'} else .18 if name=='_Metallic' else .45 if name=='_Glossiness' else value) for name,value in floats]
        material_id=new('casing/provisional_material',objects[body_material],flat)
        burnt_body=next(i for i,o in objects.items() if o.type.name=='Material' and tree(i)['m_Name']=='SOL_Exploded_5AT_engine_surface')
        body_group=next(g for g in explosion['materialSwaps'] if g['swapMaterial']['m_PathID']==burnt_body)
        for description in plan['casing_meshes']:
            level=description['lod'];label='casing_LOD'+str(level)
            mesh,mh=mesh_tree(supports[description['support_mesh_name']]);mid=new(label+'/mesh',mesh_template,mesh)
            go=copy.deepcopy(tree(template_go));go['m_Name']='Artwork106 heater casings LOD'+str(level);go['m_Component']=[]
            gid=new(label+'/go',objects[template_go],go)
            tr=copy.deepcopy(tree(template_tr));tr.update(m_GameObject=ref(gid),m_Father=ref(root_tr),m_Children=[],
                m_LocalPosition=dict(x=0.,y=0.,z=0.),m_LocalRotation=dict(x=0.,y=0.,z=0.,w=1.),m_LocalScale=dict(x=1.,y=1.,z=1.))
            tid=new(label+'/transform',objects[template_tr],tr)
            mf=copy.deepcopy(tree(template_mf));mf.update(m_GameObject=ref(gid),m_Mesh=ref(mid));fid=new(label+'/filter',objects[template_mf],mf)
            mr=copy.deepcopy(tree(template_renderer));mr.update(m_GameObject=ref(gid),m_Materials=[ref(material_id)]);rid=new(label+'/renderer',objects[template_renderer],mr)
            go['m_Component']=[dict(component=ref(i)) for i in [tid,fid,rid]];objects[gid].save_typetree(go);trees[gid]=go
            root['m_Children'].append(ref(tid));lod['m_LODs'][level]['renderers'].append(dict(renderer=ref(rid)))
            body_group['affectedGameObjects'].append(ref(gid))
            casing_records.append(dict(lod=level,go=gid,mesh_id=mid,renderer_id=rid,
                triangles=sum(np.asarray(p).size//3 for p in mh.get_triangles()),paint_uvs_deferred_to_part2=True))
    lamp_records=[]
    for description in plan.get('lamp_cheek_meshes',[]):
        level=description['lod'];support_name=description['support_mesh_name'];label=support_name
        metal='bezel' in support_name.lower()
        mesh,mh=mesh_tree(supports[support_name]);mid=new(label+'/mesh',mesh_template,mesh)
        go=copy.deepcopy(tree(template_go));go['m_Name']=label;go['m_Component']=[]
        gid=new(label+'/go',objects[template_go],go)
        tr=copy.deepcopy(tree(template_tr));tr.update(m_GameObject=ref(gid),m_Father=ref(root_tr),m_Children=[],
            m_LocalPosition=dict(x=0.,y=0.,z=0.),m_LocalRotation=dict(x=0.,y=0.,z=0.,w=1.),m_LocalScale=dict(x=1.,y=1.,z=1.))
        tid=new(label+'/transform',objects[template_tr],tr)
        mf=copy.deepcopy(tree(template_mf));mf.update(m_GameObject=ref(gid),m_Mesh=ref(mid));fid=new(label+'/filter',objects[template_mf],mf)
        mr=copy.deepcopy(tree(template_renderer));mr.update(m_GameObject=ref(gid),m_Materials=[ref(steel if metal else material_id)])
        rid=new(label+'/renderer',objects[template_renderer],mr)
        go['m_Component']=[dict(component=ref(i))for i in [tid,fid,rid]];save(gid,go)
        root['m_Children'].append(ref(tid));lod['m_LODs'][level]['renderers'].append(dict(renderer=ref(rid)))
        (group if metal else body_group)['affectedGameObjects'].append(ref(gid))
        lamp_records.append(dict(lod=level,go=gid,mesh_id=mid,renderer_id=rid,metal=metal,triangles=sum(np.asarray(p).size//3 for p in mh.get_triangles()),paint_uvs_deferred_to_part2=not metal))
    save(root_tr,root);save(lod_id,lod)
    # The rebuilt upper shell replaces part of the old fairing collision mesh.
    # Match that real surface in both native collision categories; never leave
    # an invisible old shoulder or a new walk-through hole behind the optics.
    front_colliders=[]
    front_shell=next((r for r in lamp_records if r['lod']==0 and not r['metal']),None)
    if front_shell:
        for purpose,parent,template_collider in [('walk',7486278238407100727,1739223882097546109),('items',5220938897655618933,3255344105023861061)]:
            for ancestor in [parent,-1987849007892046622]:
                tv=tree(ancestor)
                assert np.allclose(list(tv['m_LocalPosition'].values()),[0,0,0],atol=1e-6)
                assert np.allclose(list(tv['m_LocalRotation'].values()),[0,0,0,1],atol=1e-6)
                assert np.allclose(list(tv['m_LocalScale'].values()),[1,1,1],atol=1e-6)
            label='front_surface_collision/'+purpose
            go=copy.deepcopy(tree(template_go));go['m_Name']='Artwork106 front shell '+purpose+' collider';go['m_Component']=[]
            gid=new(label+'/go',objects[template_go],go)
            tr=copy.deepcopy(tree(template_tr));tr.update(m_GameObject=ref(gid),m_Father=ref(parent),m_Children=[],
                m_LocalPosition=dict(x=0.,y=0.,z=0.),m_LocalRotation=dict(x=0.,y=0.,z=0.,w=1.),m_LocalScale=dict(x=1.,y=1.,z=1.))
            tid=new(label+'/transform',objects[template_tr],tr)
            collider=copy.deepcopy(tree(template_collider));collider.update(m_GameObject=ref(gid),m_Mesh=ref(front_shell['mesh_id']))
            cid=new(label+'/collider',objects[template_collider],collider)
            go['m_Component']=[dict(component=ref(i))for i in [tid,cid]];save(gid,go)
            pt=copy.deepcopy(tree(parent));pt['m_Children'].append(ref(tid));save(parent,pt)
            front_colliders.append(dict(purpose=purpose,go=gid,transform=tid,collider=cid,mesh=front_shell['mesh_id']))
    # Mount translations are distinct from optic orientation and beam aim.
    paths={}
    def collect(tid,prefix=''):
        for child in tree(tid)['m_Children']:
            cid=child['m_PathID'];name=tree(tree(cid)['m_GameObject']['m_PathID'])['m_Name'];path=(prefix+'/'+name).lstrip('/')
            paths[path]=cid if path not in paths else None;collect(cid,path)
    collect(root_tr)
    transform_records=[]
    for patch in plan.get('transform_patches',[]):
        tid=paths[patch['path']];assert tid is not None,('Ambiguous mount path',patch['path'])
        value=copy.deepcopy(tree(tid));old_rotation=copy.deepcopy(value['m_LocalRotation'])
        if 'local_position' in patch:value['m_LocalPosition']=patch['local_position']
        if 'local_rotation' in patch:value['m_LocalRotation']=patch['local_rotation']
        if 'local_scale' in patch:value['m_LocalScale']=patch['local_scale']
        if patch.get('rotation_unchanged'):assert value['m_LocalRotation']==old_rotation
        save(tid,value);transform_records.append(dict(id=tid,**patch))
    explosion['mats']=[g['swapMaterial'] for g in explosion['materialSwaps']]
    explosion['affectedGos']=[p for g in explosion['materialSwaps'] for p in g['affectedGameObjects']]
    explosion['affectedGosLengths']=[len(g['affectedGameObjects']) for g in explosion['materialSwaps']]
    save(handler_id,explosion)
    asset_id=next(i for i,o in objects.items() if o.type.name=='AssetBundle');asset=copy.deepcopy(tree(asset_id))
    asset['m_PreloadTable'].extend(ref(i) for i in added)
    assert len(asset['m_Container'])==1
    asset['m_Container'][0][1]['preloadSize']=len(asset['m_PreloadTable']);save(asset_id,asset)
    package=args.out/'Wardale 5AT';shutil.copytree(source,package)
    out=package/'ccl_bundle';out.write_bytes(next(iter(env.files.values())).save(packer=(67,65)))
    fresh=UnityPy.load(str(out));actual={o.path_id:o for o in fresh.objects}
    assert set(actual)==set(before)|set(added)
    for i,data in before.items():
        if i not in changed: assert actual[i].get_raw_data()==data,('Unrelated object changed',i)
        if objects[i].type.name in ['Texture2D','Shader','AudioClip','AnimationClip','AnimatorController','MeshCollider','BoxCollider','Material']:
            assert actual[i].get_raw_data()==data,('Protected object changed',i)
        if objects[i].type.name=='MonoBehaviour' and i in changed: assert i==handler_id
    assert sha(baseline)==FROZEN
    crc=0
    for f in next(iter(fresh.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader') else f.bytes,crc)
    result=dict(status='part1_geometry_candidate_requires_integrated_review_do_not_install',baseline=str(baseline),baseline_sha256=FROZEN,
        candidate=str(out),candidate_sha256=sha(out),candidate_crc=crc,
        geometry_manifest=str(plan_path),geometry_manifest_sha256=sha(plan_path),support_sha256=sha(support_path),
        changed_ids=sorted(changed),added_ids=added,meshes=proofs,hardware=hardware_records,casings=casing_records,lamp_surfaces=lamp_records,front_surface_colliders=front_colliders,transform_patches=transform_records,
        runtime_sha256=sha(package/'Wardale5ATPaints.dll'),
        protected_simulation_control_colliders_audio_shaders_materials_textures_exact=True,
        exterior_collision_mesh_allowlist=permitted_exterior_collision_meshes,
        new_hardware_native_LODs_and_explosion_binding=True)
    (args.out/'candidate-receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ['status','candidate','candidate_sha256','candidate_crc']},indent=2))


if __name__=='__main__':main()
