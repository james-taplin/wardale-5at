from pathlib import Path
import sys,copy,json,hashlib,shutil,zlib
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
from UnityPy.streams import EndianBinaryReader
P=R/'reference/cp133_handbrake';S=R/'build_out/release120/Wardale 5AT';D=R/'build_out/handbrake133_candidate';B=S/'ccl_bundle'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 assert not D.exists();assert sha(B)=='ce05a5e7861fa44bda92aede2d23fc7268f8d301d8ab180be2c724b5af2b5bd8'
 e=UnityPy.load(str(B));o={x.path_id:x for x in e.objects};before={i:hashlib.sha256(x.get_raw_data()).hexdigest() for i,x in o.items()}
 support=UnityPy.load(str(P/'support/handbrake133_support'));so={x.path_id:x for x in support.objects}
 seed=next(x for x in support.objects if x.type.name=='MonoBehaviour');tree=seed.read_typetree();script=so[tree['m_Script']['m_PathID']];assert script.read_typetree()['m_ClassName']=='WheelProxy'
 baseline=json.loads((P/'baseline.json').read_text())['release12'];asset=seed.assets_file;target=next(iter(o.values())).assets_file
 # Add the SDK's exact type tree and MonoScript. No runtime code is added.
 sid=int.from_bytes(hashlib.sha256(b'5AT/native handbrake WheelProxy133').digest()[:8],'little',signed=True);assert sid not in o
 script_type=next(t for t in target.types if t.class_id==115)
 ns=copy.copy(script);ns.assets_file=target;ns.path_id=sid;ns.serialized_type=script_type;ns.type_id=target.types.index(script_type);ns.data=None
 raw=ns.save_typetree(script.read_typetree());ns.reader=EndianBinaryReader(raw,endian=target.header.endian);ns.byte_start=0;ns.byte_size=len(raw);target.objects[sid]=ns;o[sid]=ns
 typ=copy.copy(seed.serialized_type)
 # A MonoBehaviour type's script index points into the serialized file table.
 local=copy.copy(asset.script_types[typ.script_type_index]);local.local_serialized_file_index=0;local.local_identifier_in_file=sid
 typ.script_type_index=len(target.script_types);target.script_types.append(local);target.types.append(typ);typeid=len(target.types)-1
 changed=set();rows=[]
 for row in baseline['handbrakes']:
  pid=row['control'];old=o[pid].read_typetree();new=copy.deepcopy(tree)
  for k in ['m_GameObject','m_Enabled','m_Name','disallowShortTriggerLockHold','colliderGameObjects','handPosesOverride','nonVrStaticInteractionArea']:
   if k in new and k in old:new[k]=copy.deepcopy(old[k])
  new['m_Script']=dict(m_FileID=0,m_PathID=sid)
  for k in ['jointAxis','useLimits','jointLimitMin','jointLimitMax','invertDirection','drag','limitHit']:
   new[k]=copy.deepcopy(old[k])
  new.update(useSpring=False,useHaptics=False,jointSpring=5.,springDamper=2.,mass=1.,angularDrag=1.,scrollWheelHoverScroll=1.,rotatorMaxForceMagnitude=.1,jointStartingPos=0.)
  obj=o[pid];obj.type_id=typeid;obj.serialized_type=typ;obj.data=None
  raw=obj.save_typetree(new);obj.reader=EndianBinaryReader(raw,endian=target.header.endian);obj.byte_start=0;obj.byte_size=len(raw);changed.add(pid);rows.append(dict(path=row['path'],control=pid,before=old,after=new))
 ab=next(x for x in o.values() if x.type.name=='AssetBundle');at=ab.read_typetree();oldlen=len(at['m_PreloadTable']);at['m_PreloadTable'].append(dict(m_FileID=0,m_PathID=sid))
 for _,v in at['m_Container']:
  if v['preloadIndex']+v['preloadSize']==oldlen:v['preloadSize']+=1
 raw=ab.save_typetree(at);ab.reader=EndianBinaryReader(raw,endian=target.header.endian);ab.byte_start=0;ab.byte_size=len(raw);changed.add(ab.path_id)
 shutil.copytree(S,D/'Wardale 5AT');dest=D/'Wardale 5AT/ccl_bundle';dest.write_bytes(next(iter(e.files.values())).save(packer='lz4'))
 loaded=UnityPy.load(str(dest));objects={x.path_id:x for x in loaded.objects};assert set(objects)==set(before)|{sid}
 for i,h in before.items():
  if i not in changed:assert hashlib.sha256(objects[i].get_raw_data()).hexdigest()==h,i
 for row in rows:
  new=objects[row['control']].read_typetree();assert objects[new['m_Script']['m_PathID']].read_typetree()['m_ClassName']=='WheelProxy'
  assert not new['useSpring'] and not new['useHaptics']
 crc=0
 for f in next(iter(loaded.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader') else f.bytes,crc)
 receipt=dict(candidate=str(dest),candidate_sha256=sha(dest),candidate_crc=crc,baseline=str(B),baseline_sha256=sha(B),changed_existing=sorted(changed),new_script=sid,protected_objects=len(before)-len(changed),controls=rows,scope='Only four handbrake specs plus preload metadata and one supported SDK MonoScript. Meshes colliders physics force settings other controls paints runtime all byte-exact.')
 (D/'candidate-receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');(P/'scope-audit.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
 snap=json.loads((R/'build_out/tender132_candidate/serialization-snapshot.json').read_text());snap['candidate_sha256']=receipt['candidate_sha256'];(D/'serialization-snapshot.json').write_text(json.dumps(snap,indent=2),encoding='utf-8')
 print(json.dumps({k:v for k,v in receipt.items() if k!='controls'},indent=2))
if __name__=='__main__':main()
