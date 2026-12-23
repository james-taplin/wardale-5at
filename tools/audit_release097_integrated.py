"""Verify protected runtime data, exact guard split and embedded 2K paints."""
from pathlib import Path
import collections,json,sys,zipfile
ROOT=Path(__file__).resolve().parents[1]
helpers=(ROOT/'tools/audit_builtin094.py').read_text()
exec(compile(helpers[:helpers.index('b=Bundle(a.baseline)')],'bundle_helpers','exec'))
old,new=Bundle(a.baseline),Bundle(a.candidate);results=[]
def record(ok,label,**details):results.append(dict(passed=bool(ok),check=label,**details))
def guard(b,g):return bool(g) and b.tree(g).get('m_Name','').startswith('Running gear guard ')
def protected(b,kind):
 if kind not in {'Transform','GameObject','MonoBehaviour','BoxCollider'}:return b.inventory(kind)
 rows=collections.Counter()
 for obj in b.env.objects:
  if obj.type.name!=kind:continue
  d=b.tree(obj.path_id);g=obj.path_id if kind=='GameObject' else b.goid(obj.path_id)
  if guard(b,g):continue
  if kind=='Transform':
   d=dict(d);d['m_Children']=[p for p in d['m_Children'] if not guard(b,b.goid(p['m_PathID']))]
  value=b.norm(d)
  if kind=='MonoBehaviour' and b.tree(d['m_Script']['m_PathID'])['m_ClassName']=='CustomCarPack':value.pop('Version',None)
  rows[digest(value)]+=1
 return rows
for kind in sorted({o.type.name for o in old.env.objects}|{o.type.name for o in new.env.objects}):
 if kind=='AssetBundle':continue
 x,y=protected(old,kind),protected(new,kind)
 record(x==y,kind+' full normalized content unchanged outside exact guard split',removed=sum((x-y).values()),added=sum((y-x).values()))
guards=[]
for obj in new.env.objects:
 if obj.type.name!='GameObject' or not guard(new,obj.path_id):continue
 g=obj.path_id;d=new.tree(g);path=new.pathgo(g);items='/[items]@' in path;rear=d['m_Name'].endswith(' under cab');side=-1 if ' -1' in d['m_Name'] else 1
 parts={}
 for c in new.comps(g):
  cls=new.objects[c].type.name
  if cls=='MonoBehaviour':cls=new.tree(new.tree(c)['m_Script']['m_PathID'])['m_ClassName']
  parts[cls]=new.tree(c)
 expected={'Transform','BoxCollider'}|({'GrabberRaycastPassThroughProxy'} if items else set())
 record(set(parts)==expected,'exact native guard components '+path)
 t=parts['Transform'];box=parts['BoxCollider'];position=[t['m_LocalPosition'][k] for k in 'xyz'];size=[box['m_Size'][k] for k in 'xyz']
 expectedpos=[side*.975,.70,-3.22] if rear else [side*.975,.90,1.735]
 expectedsize=[.760,1.32,.98] if rear else [.760,1.72,8.93]
 record(all(abs(a-b)<1e-5 for a,b in zip(position,expectedpos)) and all(abs(a-b)<1e-5 for a,b in zip(size,expectedsize)) and box['m_Enabled'] and not box['m_IsTrigger'], 'exact split guard dimensions '+path)
 record(all(abs(box['m_Center'][k])<1e-6 for k in 'xyz') and t['m_LocalScale']==dict(x=1.0,y=1.0,z=1.0) and t['m_LocalRotation']==dict(x=0.0,y=0.0,z=0.0,w=1.0),'guard local frame preserved '+path)
 guards.append(dict(path=path,items=items,rear=rear,side=side))
record(len(guards)==8 and len({(g['items'],g['rear'],g['side']) for g in guards})==8,'exactly eight split boxes, both sides and both native layers')
record(collections.Counter((k,old.identity(v.path_id)) for k,v in old.env.container.items())==collections.Counter((k,new.identity(v.path_id)) for k,v in new.env.container.items()),'asset container semantic identity unchanged')
def version(b):
 return [b.tree(o.path_id)['Version'] for o in b.env.objects if o.type.name=='MonoBehaviour' and b.tree(b.tree(o.path_id)['m_Script']['m_PathID'])['m_ClassName']=='CustomCarPack']
record(version(old)==['0.9.6'] and version(new)==['0.9.7'],'pack version 0.9.6 to 0.9.7 only')
pack=a.candidate.parent;info=json.loads((pack/'Info.json').read_text(encoding='utf-8-sig'))
record(info['Id']=='PROTO5AT' and info['Version']=='0.9.7','canonical UMM identity and new version')
record(info['Requirements']==['DVCustomCarLoader','DVCustomLicenses'] and info['LoadAfter']==['SkinManagerMod'],'existing mandatory dependencies; optional SM ordering')
record(info['AssemblyName']=='Wardale5ATPaints.dll' and info['EntryMethod']=='Wardale5AT.Paints.Load','one pack-specific paint entry point')
record((pack/'Wardale5ATPaints.dll').read_bytes()==(ROOT/'runtime/build/Wardale5ATPaints.dll').read_bytes(),'exact compiled loader included')
with zipfile.ZipFile(ROOT/'build_out/release096_skin_damage/Wardale 5AT Builtin Paints 0.9.6.zip') as z:
 count=0
 for name in z.namelist():
  if name.endswith('.png') or name.endswith('/skin.json'):
   relative=name.split('/',1)[1];count+=1
   record((pack/'BuiltinPaints'/relative).read_bytes()==z.read(name),'exact former companion data '+relative)
 record(count==24,'six definitions and eighteen 2K source PNGs retained')
record(len(list(pack.rglob('Info.json')))==1,'single mod root without a nested companion identity')
report=dict(version='0.9.7',baseline=str(a.baseline),candidate=str(a.candidate),baseline_sha256=sha(a.baseline.read_bytes()),candidate_sha256=sha(a.candidate.read_bytes()),checks=len(results),failures=sum(not r['passed'] for r in results),results=results)
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(dict(checks=report['checks'],failures=report['failures'],failed=[r for r in results if not r['passed']]),indent=2));sys.exit(bool(report['failures']))
