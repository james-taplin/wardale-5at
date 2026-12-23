"""Independent read-only comparison of installed122 and combined124v2.

Writes only the audit receipt. Does not import producer mutation helpers,
modify either package, install, or launch Unity.
"""
from pathlib import Path
import sys,json,hashlib,copy,zlib,datetime
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/asset_reader'))
import UnityPy
BASE=Path(r'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT')
CAND=ROOT/'build_out/artwork124_combined_v2/Wardale 5AT'
OUT=ROOT/'reference/cp124_combined_v2/preservation-audit.json'
BASE_PIN='872df17d1e3b63ec2281c5c3393a9623ae66974f505e9f95e1893ae88b44f95b'
CAND_PIN='ab465a6925aed2880586a0953e8b5127c3ee391d0a2dbbc83853760b2e18290e'
sha=lambda b:hashlib.sha256(b).hexdigest()
file_sha=lambda p:sha(Path(p).read_bytes())

def refs(v,path=''):
 if isinstance(v,dict):
  if set(v)=={'m_FileID','m_PathID'}:yield path,v
  else:
   for k,x in v.items():yield from refs(x,path+'.'+k)
 elif isinstance(v,(list,tuple)):
  for i,x in enumerate(v):yield from refs(x,path+'['+str(i)+']')

def package_files(folder):
 return {p.relative_to(folder).as_posix():p for p in folder.rglob('*')if p.is_file()}

def main():
 report=dict(status='audit_in_progress',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base=str(BASE),candidate=str(CAND),scope='Serialized object preservation, native stream slices, existing interactions, new/changed local pointers and package runtime/config bytes; no Unity/gameplay/visual acceptance.')
 failures=[];notes=[]
 try:
  base_hash=file_sha(BASE/'ccl_bundle');candidate_hash=file_sha(CAND/'ccl_bundle');report['pins']=dict(base_sha256=base_hash,candidate_sha256=candidate_hash,expected_base=BASE_PIN,expected_candidate=CAND_PIN,match=base_hash==BASE_PIN and candidate_hash==CAND_PIN)
  if not report['pins']['match']:raise ValueError('Input pin mismatch; do not audit changing inputs')
  receipt_paths=[ROOT/'build_out/artwork124_front_uv_pilot_v3/front-receipt.json',ROOT/'build_out/artwork124_front_caps_v3/caps-receipt.json',ROOT/'build_out/artwork124_exterior_details/exterior-details-receipt.json']
  receipts=[json.loads(p.read_text())for p in receipt_paths];delta_path=ROOT/'build_out/artwork124_controls_recovery/recovery-delta.json';delta=json.loads(delta_path.read_text());tex_path=ROOT/'build_out/artwork124_front_textures/texture-receipt.json';tex_receipt=json.loads(tex_path.read_text())
  allowed_changed=set().union(*(set(r.get('changed_ids',[]))for r in receipts),{r['mesh_filter_id']for r in delta['changes']});allowed_added=set().union(*(set(r.get('added_ids',[]))for r in receipts))
  report['allowlist_sources']=[dict(path=str(p),sha256=file_sha(p))for p in receipt_paths+[delta_path]]
  report['receipt_path_resolution']='Requested caps_v3 receipt resolves to existing artwork124_front_caps_v3/caps-receipt.json; no artwork124_caps_v3 folder exists.'
  A=UnityPy.load(str(BASE/'ccl_bundle'));B=UnityPy.load(str(CAND/'ccl_bundle'));ao={o.path_id:o for o in A.objects};bo={o.path_id:o for o in B.objects};ah={i:sha(o.get_raw_data())for i,o in ao.items()};bh={i:sha(o.get_raw_data())for i,o in bo.items()};common=set(ao)&set(bo);changed={i for i in common if ah[i]!=bh[i]};added=set(bo)-set(ao);removed=set(ao)-set(bo)
  unexpected=changed-allowed_changed;unexpected_added=added-allowed_added;missing_added=allowed_added-added;unused_changed=allowed_changed-changed
  report['serialized']=dict(base_objects=len(ao),candidate_objects=len(bo),common_objects=len(common),changed_objects=len(changed),added_objects=len(added),removed_ids=sorted(removed),allowed_changed_ids=sorted(allowed_changed),allowed_added_ids=sorted(allowed_added),actual_changed=[dict(id=i,type=bo[i].type.name,before_sha256=ah[i],after_sha256=bh[i])for i in sorted(changed)],actual_added=[dict(id=i,type=bo[i].type.name,sha256=bh[i])for i in sorted(added)],unexpected_changed_ids=sorted(unexpected),unexpected_added_ids=sorted(unexpected_added),expected_added_missing=sorted(missing_added),allowed_changed_but_exact=sorted(unused_changed),outside_allowlist_byte_exact=not unexpected and not unexpected_added and not removed)
  if unexpected or unexpected_added or removed or missing_added:failures.append('Serialized object changes/additions/removals differ from the supplied receipt allowlist')
  cache_a={};cache_b={}
  def tree(i,base=False):
   cache=cache_a if base else cache_b;objects=ao if base else bo
   if i not in cache:cache[i]=objects[i].read_typetree()
   return cache[i]
  controls=[]
  for row in delta['changes']:
   i=row['mesh_filter_id'];expected=copy.deepcopy(tree(i,True));expected['m_Mesh']=row['after_mesh'];mid=row['after_mesh']['m_PathID'];ok=bo[i].type.name=='MeshFilter'and tree(i)==expected and mid in common and ah[mid]==bh[mid]==row['restored_mesh_sha256'];controls.append(dict(id=i,control=row['control'],reference_only=tree(i)==expected,restored_mesh=mid,retained_original_mesh_exact=mid in common and ah[mid]==bh[mid],matches_recorded_original_hash=mid in bo and bh[mid]==row['restored_mesh_sha256'],pass_=ok))
  report['control_recovery']=dict(count=len(controls),all_reference_only_and_original_meshes_exact=all(r['pass_']for r in controls),rows=controls)
  if not all(r['pass_']for r in controls):failures.append('Control reference-only/original-mesh preservation failed')
  protected_path=ROOT/'reference/cp106_artwork/cab/protected-control-baseline.json';protected=json.loads(protected_path.read_text())['objects'];interaction_bad=[]
  for item in protected:
   i=item['id']
   if i not in common or ah[i]!=bh[i]or ah[i]!=item['sha256']:interaction_bad.append(i)
  report['interactions']=dict(golden_source=str(protected_path),golden_sha256=file_sha(protected_path),count=len(protected),expected_count=696,all_byte_exact_to_installed_and_golden=not interaction_bad,failed_ids=interaction_bad)
  if len(protected)!=696 or interaction_bad:failures.append('The696 protected interaction records are not all present/exact')
  broken=[];external=[];checked_refs=0
  for i in sorted(added|changed):
   for field,ref in refs(tree(i)):
    if ref['m_FileID']!=0:
     external.append(dict(object=i,field=field,file_id=ref['m_FileID'],path_id=ref['m_PathID']));continue
    if ref['m_PathID']==0:continue
    checked_refs+=1
    if ref['m_PathID']not in bo:broken.append(dict(object=i,type=bo[i].type.name,field=field,missing_path_id=ref['m_PathID'],new_object=i in added))
  report['local_pptrs']=dict(scope='All added and changed objects; unchanged objects are byte-exact and cannot introduce new references.',objects_checked=len(added|changed),nonnull_local_references_checked=checked_refs,broken=broken,external_references_not_resolved=external,new_objects_have_no_broken_local_references=not any(r['new_object']for r in broken),changed_objects_have_no_broken_local_references=not any(not r['new_object']for r in broken))
  if broken:failures.append('Broken local PPtrs found in new/changed objects')
  af=next(iter(A.files.values())).files;bf=next(iter(B.files.values())).files
  def resources(files):return{k:v.bytes for k,v in files.items()if not hasattr(v,'objects')}
  ar=resources(af);br=resources(bf)
  def payload(objects,i,streams):
   t=objects[i].read_typetree();s=t.get('m_StreamData',{})
   if s.get('size',0):
    name=s['path'].replace('\\','/').rsplit('/',1)[-1];return streams[name][s['offset']:s['offset']+s['size']],dict(path=name,offset=s['offset'],size=s['size'])
   return objects[i].read().get_image_data(),dict(path=None,offset=0,size=0)
  texture_allowed=set()
  def collect_texture_ids(value):
   if isinstance(value,dict):
    if 'texture_id'in value:texture_allowed.add(value['texture_id'])
    for x in value.values():collect_texture_ids(x)
   elif isinstance(value,list):
    for x in value:collect_texture_ids(x)
  collect_texture_ids(tex_receipt)
  report['texture_stream_allowlist_source']=dict(path=str(tex_path),sha256=file_sha(tex_path),ids=sorted(texture_allowed))
  textures=[];aotextures=[];texture_bad=[];intervals={}
  for i,o in ao.items():
   if o.type.name!='Texture2D':continue
   t=tree(i,True);name=t['m_Name'];pa,sa=payload(ao,i,ar);pb,sb=payload(bo,i,br);exact=pa==pb;metadata=ah[i]==bh[i];row=dict(id=i,name=name,serialized_object_exact=metadata,stream_payload_exact=exact,stream=sa,compressed_payload_sha256_before=sha(pa),compressed_payload_sha256_after=sha(pb),payload_bytes=len(pa));textures.append(row)
   if 'ao'in name.lower()or'occlusion'in name.lower():aotextures.append(row)
   if not metadata or not exact and i not in texture_allowed:texture_bad.append(i)
   if i in texture_allowed and sa['path']:intervals.setdefault(sa['path'],[]).append((sa['offset'],sa['offset']+sa['size']))
  report['textures']=dict(count=len(textures),serialized_objects_all_exact=all(t['serialized_object_exact']for t in textures),actual_changed_payloads=[t for t in textures if not t['stream_payload_exact']],unexpected_texture_changes=texture_bad)
  report['AO']=dict(classification='Every original Texture2D whose native name contains AO or occlusion (case insensitive); no numeric/image approximation.',count=len(aotextures),all_objects_and_compressed_stream_slices_byte_exact=all(t['serialized_object_exact']and t['stream_payload_exact']for t in aotextures),textures=aotextures)
  if texture_bad:failures.append('Unexpected texture metadata/payload change')
  if not aotextures or not report['AO']['all_objects_and_compressed_stream_slices_byte_exact']:failures.append('Original AO object/stream-slice preservation failed or classification found no maps')
  stream_rows=[]
  for name,old in ar.items():
   if name not in br:stream_rows.append(dict(name=name,missing=True));failures.append('Resource file missing');continue
   new=br[name];ranges=sorted(intervals.get(name,[]));merged=[]
   for start,end in ranges:
    if merged and start<=merged[-1][1]:merged[-1][1]=max(end,merged[-1][1])
    else:merged.append([start,end])
   at=0;outside=True
   for start,end in merged:
    if old[at:start]!=new[at:start]:outside=False
    at=end
   if old[at:]!=new[at:]:outside=False
   same_len=len(old)==len(new);stream_rows.append(dict(name=name,bytes_before=len(old),bytes_after=len(new),whole_file_exact=old==new,allowed_texture_ranges=merged,all_bytes_outside_allowed_texture_ranges_exact=outside and same_len,before_sha256=sha(old),after_sha256=sha(new)))
   if not outside or not same_len:failures.append('Resource bytes outside approved texture payloads changed: '+name)
  if set(br)-set(ar):failures.append('Unexpected new external resource files')
  report['resources']=dict(rows=stream_rows,unexpected_new_files=sorted(set(br)-set(ar)))
  old_files=package_files(BASE);new_files=package_files(CAND);file_rows=[];runtime_rows=[];config_rows=[]
  for name in sorted(set(old_files)|set(new_files)):
   if name=='ccl_bundle':continue
   old=old_files.get(name);new=new_files.get(name);same=old is not None and new is not None and file_sha(old)==file_sha(new);row=dict(path=name,exists_before=old is not None,exists_after=new is not None,exact=same,before_sha256=file_sha(old)if old else None,after_sha256=file_sha(new)if new else None)
   if not same:file_rows.append(row)
   if name.lower().endswith('.dll'):runtime_rows.append(row)
   if Path(name).suffix.lower()in['.json','.xml','.ini','.cfg','.toml']:
    if old and new and Path(name).suffix.lower()=='.json'and not same:
     try:
      a=json.loads(old.read_text(encoding='utf-8-sig'));b=json.loads(new.read_text(encoding='utf-8-sig'));row['top_level_differing_keys']=[k for k in sorted(set(a)|set(b))if a.get(k)!=b.get(k)];row['before_differing_fields']={k:a.get(k)for k in row['top_level_differing_keys']};row['after_differing_fields']={k:b.get(k)for k in row['top_level_differing_keys']}
     except Exception as e:row['json_diff_error']=str(e)
    config_rows.append(row)
  report['package_files']=dict(changed_added_removed_except_bundle=file_rows,runtime_DLLs=runtime_rows,runtime_DLLs_all_exact=all(r['exact']for r in runtime_rows),configuration_files=config_rows,configuration_files_all_exact=all(r['exact']for r in config_rows))
  if not report['package_files']['runtime_DLLs_all_exact']:failures.append('Runtime DLL bytes/file membership changed')
  config_deltas=[r for r in config_rows if not r['exact']]
  if config_deltas:notes.append('Configuration metadata differs from installed package; inspect package_files.configuration_files. Do not claim all configuration exact.')
  report['crc']=dict(calculated_candidate=0,producer_receipt=json.loads((CAND.parent/'combined-receipt.json').read_text())['crc'])
  for f in bf.values():report['crc']['calculated_candidate']=zlib.crc32(f.reader.bytes if hasattr(f,'reader')else f.bytes,report['crc']['calculated_candidate'])
  report['crc']['matches_producer']=report['crc']['calculated_candidate']==report['crc']['producer_receipt']
  if not report['crc']['matches_producer']:failures.append('Independent candidate CRC differs from receipt')
  report['unchanged_inputs_after_audit']=dict(base=file_sha(BASE/'ccl_bundle')==base_hash,candidate=file_sha(CAND/'ccl_bundle')==candidate_hash)
  if not all(report['unchanged_inputs_after_audit'].values()):failures.append('An input bundle changed during the audit')
  report['limitations']=['No Unity/native runtime/visual/gameplay/VR/weather/performance acceptance from this raw audit.','External PPtr targets are listed, not loaded; local target existence is checked.','Optional separate4K skin pack is outside the requested two-package comparison.','AO identification is semantic by original texture names; the all-texture plus whole-stream outside-approved-ranges comparison independently protects unnamed data too.']
 except Exception as e:
  import traceback
  failures.append(type(e).__name__+': '+str(e));report['exception']=traceback.format_exc()
 report['failures']=failures;report['notes']=notes;report['status']='fail'if failures else'pass_with_packaging_notes'if notes else'pass'
 OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(dict(status=report['status'],report=str(OUT),failures=failures,notes=notes,serialized=report.get('serialized',{}).get('outside_allowlist_byte_exact'),interactions=report.get('interactions',{}).get('count'),AO=report.get('AO',{}).get('count')),indent=2))

if __name__=='__main__':main()
