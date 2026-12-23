"""Recover CP127 group boundaries from the intact pre-removal serialization."""
from pathlib import Path
import copy, hashlib, json, sys, shutil, argparse
R=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(R/'tools/asset_reader'),str(R/'tools/artwork124')]
import UnityPy
from mesh_tools import crc
ID=8773061129404252314

def serialization_snapshot(objects, repaired_lengths=None):
    """Exact private fields + hierarchy-index references, immune to Editor OnValidate."""
    transforms={i:x.read_typetree()for i,x in objects.items()if x.type.name=='Transform'}
    by_go={t['m_GameObject']['m_PathID']:i for i,t in transforms.items()}
    rows=[]
    for pid in [ID,4976741297468838917]:
        tree=objects[pid].read_typetree();gid=tree['m_GameObject']['m_PathID'];root=by_go[gid]
        paths=[]
        for ref in tree['affectedGos']:
            assert ref['m_FileID']==0
            current=by_go[ref['m_PathID']];path=[]
            while current!=root:
                parent=transforms[current]['m_Father']['m_PathID'];assert parent in transforms
                path.append([p['m_PathID']for p in transforms[parent]['m_Children']].index(current));current=parent
            paths.append('/'.join(map(str,reversed(path))))
        rows.append(dict(root=objects[gid].read_typetree()['m_Name'],lengths=repaired_lengths if pid==ID and repaired_lengths is not None else tree['affectedGosLengths'],target_paths=paths))
    return dict(rows=rows)

def repair(objects):
    source=R/'build_out/artwork124_combined_v2/Wardale 5AT/ccl_bundle'
    assert hashlib.sha256(source.read_bytes()).hexdigest()=='ab465a6925aed2880586a0953e8b5127c3ee391d0a2dbbc83853760b2e18290e'
    old=next(x for x in UnityPy.load(str(source)).objects if x.path_id==ID).read_typetree()
    removal=json.loads((R/'build_out/artwork127_tender_only_charging/ports-receipt.json').read_text())
    removed=set(removal['removed_objects'])
    current=objects[ID].read_typetree();fixed=copy.deepcopy(current)
    assert old['mats']==current['mats'] and sum(old['affectedGosLengths'])==len(old['affectedGos'])==413
    groups=[];offset=0
    for length in old['affectedGosLengths']:
        group=old['affectedGos'][offset:offset+length];offset+=length
        groups.append([p for p in group if not(p['m_FileID']==0 and p['m_PathID'] in removed)])
    flat=[p for group in groups for p in group]
    assert flat==current['affectedGos'], 'Historical grouping must reproduce current flat list exactly'
    assert len(flat)==405 and len(groups)==len(current['mats'])==45
    lengths=list(map(len,groups))
    assert current['affectedGosLengths'] in (old['affectedGosLengths'],lengths)
    # CP124 registered the three tread-cap renderers only in editor materialSwaps.
    # Native damage validation proves their serialized runtime entries are missing.
    nested=[p for group in current['materialSwaps']for p in group['affectedGameObjects']]
    missing=[p for p in nested if p not in flat]
    assert len(missing)==3
    assert {objects[p['m_PathID']].read_typetree()['m_Name']for p in missing}=={'Artwork124_black_tread_caps_LOD'+str(i)for i in range(3)}
    assert [p for p in nested if p not in missing]==flat
    assert all(p in current['materialSwaps'][1]['affectedGameObjects']for p in missing)
    lengths=[len(group['affectedGameObjects'])for group in current['materialSwaps']]
    assert sum(lengths)==len(nested)==408
    fixed['affectedGos']=nested
    fixed['affectedGosLengths']=lengths
    assert all(fixed[k]==current[k] for k in current if k not in ('affectedGosLengths','affectedGos'))
    objects[ID].save_typetree(fixed)
    return dict(object_id=ID,fields=['affectedGosLengths','affectedGos'],old_lengths=current['affectedGosLengths'],new_lengths=lengths,old_sum=sum(current['affectedGosLengths']),new_sum=sum(lengths),old_target_count=405,new_target_count=408,runtime_targets_sha256=hashlib.sha256(json.dumps(nested,sort_keys=True).encode()).hexdigest(),all_existing_flat_references_preserved_in_order=True,added_existing_tread_cap_references=missing,materials_unchanged=True,source_grouping_sha256=removal['source_sha256'],removed_cp127_references=8,changed_groups=[dict(index=i,before=a,after=b)for i,(a,b)in enumerate(zip(current['affectedGosLengths'],lengths))if a!=b])

if __name__=='__main__':
    src=R/'build_out/polish129_geometry_clearance_v2/Wardale 5AT'
    ap=argparse.ArgumentParser();ap.add_argument('--out',default='polish129_serialization_pilot_v2');args=ap.parse_args()
    out=R/'build_out'/args.out;assert not out.exists()
    e=UnityPy.load(str(src/'ccl_bundle'));o={x.path_id:x for x in e.objects};before={i:x.get_raw_data()for i,x in o.items()}
    proof=repair(o);print(json.dumps(proof),flush=True)
    dest=out/'Wardale 5AT';shutil.copytree(src,dest);file=dest/'ccl_bundle';file.write_bytes(next(iter(e.files.values())).save(packer=(67,65)))
    v=UnityPy.load(str(file));vo={x.path_id:x for x in v.objects}
    assert set(vo)==set(before) and all(vo[i].get_raw_data()==raw for i,raw in before.items()if i!=ID)
    assert vo[ID].read_typetree()['affectedGosLengths']==proof['new_lengths']
    assert hashlib.sha256(json.dumps(vo[ID].read_typetree()['affectedGos'],sort_keys=True).encode()).hexdigest()==proof['runtime_targets_sha256']
    report=dict(candidate=str(file),candidate_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),candidate_crc=crc(v),baseline=str(src/'ccl_bundle'),serialization_repairs=[proof],all_other_objects_byte_exact=True)
    (out/'candidate-receipt.json').write_text(json.dumps(report,indent=2))
    (out/'serialization-snapshot.json').write_text(json.dumps(dict(candidate_sha256=report['candidate_sha256'],negative=serialization_snapshot(o),candidate=serialization_snapshot(vo)),indent=2))
    print(json.dumps(report),flush=True)
