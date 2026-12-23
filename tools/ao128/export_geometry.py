"""Current127 AO receivers/occluders with independent masks and motion contexts."""
from pathlib import Path
import collections, hashlib, json, sys
import numpy as np
from inventory import R,OUT,B,PIN,load_context
from UnityPy.helpers.MeshHelper import MeshHandler
import UnityPy

OPAQUE={'Standard','Standard (Specular setup)','5AT/Dry Interior','5AT/Matte Underframe','5AT/Standard Geometry AO','5AT/Dry Interior Geometry AO','5AT/Matte Underframe Geometry AO'}
NORMAL_ROOTS={'PROTO5AT_template','PROTO5AT_tender_template','PROTO5AT_interior','PROTO5AT_interactables','PROTO5AT_tender_interactables'}

def masks(material):
    n=material['name'].lower();shader=material['shader'];mode=material['floats'].get('_Mode',0)
    opaque=shader in OPAQUE and mode==0
    optical=n=='water'or any(k in n for k in ['lens','glass','light','glow','water_column'])
    receiver=opaque and not optical and not any(k in n for k in ['label','dial','scale','infoplate','plate_text','instruments','needle','fuel_flow'])
    # Opaque physical dial/label plates can occlude neighbours without receiving
    # AO that would obscure their markings. Optical planes are neither.
    occluder=opaque and not optical
    return receiver,occluder

def motion(path):
    vehicle='tender'if'tender'in path.split('/')[0]else'engine';parts=path.split('/');low=path.lower()
    if '/[anim] wheels/'in path or '/[anim] reverser/'in path:
        k=next(i for i,p in enumerate(parts)if p in ['[anim] wheels','[anim] reverser']);return 'rigid','/'.join(parts[:k+2])
    if '/[axle]/'in path:
        k=parts.index('[axle]');return 'rigid','/'.join(parts[:k+2])
    if 'Native cylinder shoe carrier/'in path:return 'rigid',path.split('Native cylinder shoe carrier/')[0]+'Native cylinder shoe carrier'
    if '/5AT articulated connection/'in path:return 'rigid',path.rsplit('/',1)[0]
    if any(k in low for k in ['wiper rotor','indicator ','needle_','/needle/','/fuel flow gauge/spindle']):return 'rigid',path.rsplit('/',1)[0]
    if '/Controls/Control 'in path:
        # Control root contains the native moving visual. Spindle spacers and
        # surrounding static fittings are siblings and remain fixed.
        k=next(i for i,p in enumerate(parts)if p.startswith('Control '));return 'rigid','/'.join(parts[:k+1])
    if parts[0].endswith('interactables'):return 'rigid','/'.join(parts[:2])
    if '/Bogie'in path:return 'rigid','/'.join(parts[:3])
    return 'fixed',vehicle+'_fixed'

def main():
    inv=json.loads((OUT/'material-uv-inventory.json').read_text(encoding='utf-8'));assert inv['sha256']==PIN
    e,o,t,name=load_context();M={m['id']:m for m in inv['materials']};original_ids=set(o);primitive_info={}
    primitive_bundle=R/'reference/cp100_geometry_ao/primitives/ao100_primitives'
    if primitive_bundle.exists():
        pe=UnityPy.load(str(primitive_bundle))
        for obj in pe.objects:
            if obj.type.name!='Mesh':continue
            n=obj.read().m_Name
            if not n.startswith(('AO_source_builtin_','builtin_')):continue
            bid=int(n.split('_')[3]if n.startswith('AO_source_')else n.split('_')[1]);o[bid]=obj;primitive_info[bid]=dict(support_bundle=str(primitive_bundle),support_mesh_id=obj.path_id,name=n)
    transforms={i:t(i)for i in original_ids if o[i].type.name=='Transform'};gt={v['m_GameObject']['m_PathID']:i for i,v in transforms.items()}
    def inactive(g):
        result=[];i=gt[g]
        while i:
            v=transforms[i];go=t(v['m_GameObject']['m_PathID'])
            if not go['m_IsActive']:result.append(go['m_Name'])
            i=v['m_Father']['m_PathID']
        return result
    lods={}
    for i in original_ids:
        if o[i].type.name!='LODGroup':continue
        for level,lod in enumerate(t(i)['m_LODs']):
            for q in lod.get('renderers',lod.get('m_Renderers',[])):
                rid=q.get('renderer',q)['m_PathID']
                if rid:lods.setdefault(rid,set()).add(level)
    rows=[];excluded=[];meshes={};dest=OUT/'geometry';dest.mkdir(exist_ok=True,parents=True)
    for r in inv['renderers']:
        rr=dict(r);p=r['path'];root=p.split('/')[0];mid=r['mesh_id']
        if root not in NORMAL_ROOTS:rr['reason']='non_normal_prefab_root';excluded.append(rr);continue
        rr['inactive_ancestors']=inactive(r['go'])
        reason=None
        if rr['inactive_ancestors']:reason='inactive_normal_prefab_branch'
        elif not r['enabled']:reason='renderer_disabled'
        elif '/[interior LOD]/'in p:reason='fallback_cab_duplicate'
        elif any(k in p for k in ['[car plate anchor','[coupler_rig','5AT lighting','5AT intact glass']):reason='native_preview_light_or_coupler'
        if reason:rr['reason']=reason;excluded.append(rr);continue
        membership=sorted(lods.get(r['renderer_id'],set()))
        if not membership:membership=[2]if'/Visual LOD2'in p else[1]if'/Visual LOD1'in p else[0,1,2]
        rec,occ=zip(*(masks(M[i])for i in r['materials']))
        rec=list(rec);occ=list(occ)
        if not any(rec)and not any(occ):rr.update(reason='nonreceiver_nonoccluder_optical_or_unsupported_shader',submesh_receiver=rec,submesh_occluder=occ);excluded.append(rr);continue
        if mid not in o:rr['reason']='unresolved_external_builtin_geometry';excluded.append(rr);continue
        mode,group=motion(p);receiver_mode=mode;receiver_group=group
        if len(membership)>1:
            if mode=='fixed':
                # A shared native renderer cannot switch its UV2 selector per
                # LOD. Use the highest-detail fixed environment once, then
                # retain that AO at lower LODs. Static omitted/decimated nearby
                # details make the lower-LOD context an explicit approximation.
                rr['shared_fixed_reference_lod']=0
                receiver_mode='fixed';receiver_group=group
            else:
                receiver_group=group+'/LOD_shared_stable_subset';receiver_mode='rigid'
        vehicle='tender'if'tender'in root else'engine'
        rr.update(lod=min(membership),lod_levels=membership,vehicle=vehicle,domain='interior'if root=='PROTO5AT_interior'else vehicle,bake_mode=mode,rigid_group=group,receiver_group=receiver_group,receiver_mode=receiver_mode,receiver=any(rec),occluder=any(occ),submesh_eligible=rec,submesh_receiver=rec,submesh_occluder=occ,material_categories=[M[i]['category']for i in r['materials']])
        if mid not in meshes:
            source=o[mid];h=MeshHandler(source.read());h.process();parts=[np.asarray(q,dtype=np.int64).reshape(-1,3)for q in h.get_triangles()]
            attrs=dict(vertices=np.asarray(h.m_Vertices,dtype=np.float32)[:,:3],normals=np.asarray(h.m_Normals,dtype=np.float32)[:,:3],triangles=np.concatenate(parts),counts=np.asarray([len(q)for q in parts]),uv0=np.asarray(h.m_UV0,dtype=np.float32)[:,:2]if h.m_UV0 else np.empty((0,2)),tangents=np.asarray(h.m_Tangents,dtype=np.float32)if h.m_Tangents else np.empty((0,4)),uv2=np.asarray(h.m_UV2,dtype=np.float32)if h.m_UV2 else np.empty((0,3)))
            assert all(np.isfinite(a).all()for a in attrs.values()),r['path']
            file=dest/(str(mid)+'.npz')
            if file.exists():
                prior=np.load(file)
                assert set(prior.files)==set(attrs)and all(np.array_equal(prior[k],a)for k,a in attrs.items()),('Existing geometry differs',str(file))
            else:np.savez_compressed(file,**attrs)
            meshes[mid]=dict(file=str(file),name=r['mesh'],raw_sha256=hashlib.sha256(source.get_raw_data()).hexdigest(),primitive=primitive_info.get(mid))
        rows.append(rr)
    result=dict(baseline=str(B),sha256=PIN,schema='ao128-receiver-occluder-inventory-v1',renderers=rows,meshes=meshes,exclusions=excluded,material_categories={str(i):m['category']for i,m in M.items()},policy='Independent receiver/occluder masks. Fixed cannot see moving groups; rigid receivers only see own group. Distinct LOD environments separated. Shared FIXED receivers use reference LOD0 fixed context with explicit lower-LOD static-neighbour approximation; shared moving visuals use invariant own-rigid subset. Original paint/normal attributes are read-only. Primitive geometry from existing native support, no inferred white substitutes.')
    (OUT/'geometry-inventory.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(renderers=len(rows),receivers=sum(r['receiver']for r in rows),occluders=sum(r['occluder']for r in rows),meshes=len(meshes),motion=dict(collections.Counter(r['bake_mode']for r in rows)),excluded_reasons=dict(collections.Counter(r['reason']for r in excluded)),source_sha256=PIN)))
if __name__=='__main__':main()
