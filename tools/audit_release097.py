"""Independent 0.9.6 -> 0.9.7 exact preservation/narrow collider audit."""
from pathlib import Path
import collections,json,sys
ROOT=Path(__file__).resolve().parents[1]
helpers=(ROOT/'tools/audit_builtin094.py').read_text()
exec(compile(helpers[:helpers.index('b=Bundle(a.baseline)')],'audit_bundle_helpers','exec'))
old,new=Bundle(a.baseline),Bundle(a.candidate);results=[]
def record(ok,label,**details): results.append(dict(passed=bool(ok),check=label,**details))
def cls(b,i):
 d=b.tree(i);return b.tree(d['m_Script']['m_PathID'])['m_ClassName'] if b.objects[i].type.name=='MonoBehaviour' else b.objects[i].type.name
def is_new_go(b,g): return b.tree(g)['m_Name'] in {'Door walkable','[fall safety]'}
def new_component(b,i):
 g=b.goid(i)
 if not g:return False
 if is_new_go(b,g):return True
 return cls(b,i)=='GrabberRaycastPassThroughProxy' and b.tree(g)['m_Name'].startswith('Running gear guard') and '/[items]@' in b.pathgo(g)
for kind in ['Mesh','MeshFilter','MeshRenderer','Texture2D','Material','AnimationClip','AnimatorController','Animator','Light','Rigidbody']:
 x,y=old.inventory(kind),new.inventory(kind)
 record(x==y,kind+' complete normalized content unchanged',removed=sum((x-y).values()),added=sum((y-x).values()))
def rows(b,kind):
 out=collections.Counter()
 for obj in b.env.objects:
  if obj.type.name!=kind or new_component(b,obj.path_id):continue
  d=b.tree(obj.path_id)
  if kind=='Transform':
   d=dict(d);d['m_Children']=[c for c in d['m_Children'] if not is_new_go(b,b.goid(c['m_PathID']))]
  if kind=='GameObject':
   if is_new_go(b,obj.path_id):continue
   d=dict(d);d['m_Component']=[c for c in d['m_Component'] if not new_component(b,c['component']['m_PathID'])]
  n=b.norm(d)
  if kind=='MonoBehaviour' and cls(b,obj.path_id)=='CustomCarPack':n.pop('Version',None)
  out[digest(n)]+=1
 return out
for kind in ['Transform','GameObject','MonoBehaviour','BoxCollider','MeshCollider','SphereCollider','CapsuleCollider']:
 x,y=rows(old,kind),rows(new,kind)
 record(x==y,kind+' all existing data unchanged except exact declared additions',removed=sum((x-y).values()),added=sum((y-x).values()))
added=[]
for obj in new.env.objects:
 if obj.type.name=='GameObject' and is_new_go(new,obj.path_id):
  g=obj.path_id;path=new.pathgo(g);components=[cls(new,c) for c in new.comps(g)]
  record(set(components)==({'Transform','BoxCollider','InteriorNonStandardLayerProxy'} if new.tree(g)['m_Name']=='Door walkable' else {'Transform','BoxCollider','TeleportArcPassThroughProxy'}),'exact native safety components '+path)
  box=new.tree(next(c for c in new.comps(g) if cls(new,c)=='BoxCollider'))
  record(box['m_Enabled'] and bool(box['m_IsTrigger'])==(new.tree(g)['m_Name']=='[fall safety]'),'correct solid/trigger contract '+path)
  added.append(path)
passes=[]
for obj in new.env.objects:
 if obj.type.name=='MonoBehaviour' and cls(new,obj.path_id)=='GrabberRaycastPassThroughProxy' and new.tree(new.goid(obj.path_id))['m_Name'].startswith('Running gear guard'):
  path=new.pathgo(new.goid(obj.path_id));passes.append(path)
  record('/[items]@' in path,'grab pass-through scoped to item-layer gear guard '+path)
record(len(passes)==2,'two item-layer gear guards on the persistent locomotive root',paths=passes)
record(sum('/Door walkable@' in x for x in added)==14,'seven new moving-door colliders copied to normal/exploded interactables')
record(sum('/[fall safety]@' in x for x in added)==1,'one cab trigger on the persistent locomotive root')
info=json.loads((a.candidate.parent/'Info.json').read_text(encoding='utf-8-sig'))
record(info['Id']=='PROTO5AT' and info['Version']=='0.9.7','canonical mod identity, 0.9.7 metadata')
record(info['Requirements']==['DVCustomCarLoader','DVCustomLicenses'] and 'EntryMethod' not in info and not list(a.candidate.parent.rglob('*.dll')),'existing dependencies; no runtime DLL or entrypoint')
compat=a.candidate.parent.parent/'Wardale 5AT Builtin Paints';previous=a.baseline.parent.parent/'Wardale 5AT Builtin Paints'
for f in previous.rglob('*'):
 if f.is_file() and f.suffix in {'.png','.json'} and f.name!='Info.json':
  record(f.read_bytes()==(compat/f.relative_to(previous)).read_bytes(),'exact paint data retained '+str(f.relative_to(previous)))
report=dict(version='0.9.7',baseline_sha256=sha(a.baseline.read_bytes()),candidate_sha256=sha(a.candidate.read_bytes()),checks=len(results),failures=sum(not r['passed'] for r in results),results=results)
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(dict(checks=report['checks'],failures=report['failures'],failed=[r for r in results if not r['passed']]),indent=2));sys.exit(bool(report['failures']))
