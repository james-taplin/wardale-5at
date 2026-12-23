"""Compose guarded independent repair deltas; no installed files changed."""
from pathlib import Path
import sys,json,copy,hashlib,shutil,argparse
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'tools/asset_reader'),str(R/'tools/artwork124')]
import UnityPy
from mesh_tools import crc
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--caps',default='artwork124_front_caps');parser.add_argument('--out',default='artwork124_combined_v1');args=parser.parse_args()
 base=R/'build_out'/args.caps/'Wardale 5AT';textures=R/'build_out/artwork124_front_textures/Wardale 5AT';details=R/'build_out/artwork124_exterior_details/Wardale 5AT';out=R/'build_out'/args.out;assert not out.exists()
 assert sha(base/'ccl_bundle')==json.loads((base.parent/'caps-receipt.json').read_text())['sha256']
 assert sha(textures/'ccl_bundle')=='76fd48b9d03e97419a123de048251a77e11c078ed30905f49b3c6b93fe0cf5ed'
 assert sha(details/'ccl_bundle')=='cbe807853a7ff9acb0d969f774ace14b0d3732e9a8aeecde9ad96803112f9fa6'
 E=UnityPy.load(str(base/'ccl_bundle'));O={o.path_id:o for o in E.objects};before={i:o.get_raw_data()for i,o in O.items()};changed=set()
 delta=json.loads((R/'build_out/artwork124_controls_recovery/recovery-delta.json').read_text())
 for row in delta['changes']:
  i=row['mesh_filter_id'];assert hashlib.sha256(before[i]).hexdigest()==row['before_object_sha256'];t=O[i].read_typetree();assert t['m_Mesh']==row['before_mesh'];t['m_Mesh']=row['after_mesh'];O[i].save_typetree(t);changed.add(i)
 D=UnityPy.load(str(details/'ccl_bundle'));DO={o.path_id:o for o in D.objects};detail_receipt=json.loads((details.parent/'exterior-details-receipt.json').read_text())
 for i in detail_receipt['changed_ids']:
  assert i not in changed;O[i].save_typetree(DO[i].read_typetree());changed.add(i)
 TE=UnityPy.load(str(textures/'ccl_bundle'));TO={o.path_id:o for o in TE.objects};assert all(i in TO and TO[i].get_raw_data()==o.get_raw_data()for i,o in O.items()if o.type.name=='Texture2D');files=next(iter(E.files.values())).files;tf=next(iter(TE.files.values())).files;resources=[]
 for key,value in list(files.items()):
  if not hasattr(value,'objects'):
   assert key in tf and len(value.bytes)==len(tf[key].bytes);files[key]=tf[key];resources.append(key)
 package=out/'Wardale 5AT';shutil.copytree(base,package)
 source_uv=R/'build_out/artwork124_front_uv_pilot_v2/Wardale 5AT';copied=[]
 for p in textures.rglob('*'):
  if not p.is_file()or p.name=='ccl_bundle':continue
  rel=p.relative_to(textures);original=source_uv/rel
  if not original.exists()or sha(p)!=sha(original):
   assert str(rel).replace('\\','/').startswith('BuiltinPaints/');dest=package/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest);copied.append(rel.as_posix())
 file=package/'ccl_bundle';file.write_bytes(next(iter(E.files.values())).save(packer=(67,65)));V=UnityPy.load(str(file));VO={o.path_id:o for o in V.objects};assert set(VO)==set(O)
 for i,raw in before.items():
  if i not in changed:assert VO[i].get_raw_data()==raw,('Unexpected composed object',i)
 report=dict(status='combined_repairs_require_native_visual_review',candidate=str(file),sha256=sha(file),crc=crc(V),controls_restored=len(delta['changes']),exterior_meshes=len(detail_receipt['changed_ids']),changed_from_caps=sorted(changed),resources_replaced=resources,builtin_PNGs=copied,all_other_caps_stage_objects_exact=True,source_receipts=['artwork124_front_caps/caps-receipt.json','artwork124_front_textures/texture-receipt.json','artwork124_exterior_details/exterior-details-receipt.json','artwork124_controls_recovery/recovery-receipt.json'])
 (out/'combined-receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in ['changed_from_caps']}),flush=True)

if __name__=='__main__':main()
