"""Release finish protection versus the separately verified buffer candidate."""
from pathlib import Path
import collections, copy, json, re, sys
ROOT=Path(__file__).resolve().parents[1]
helper=(ROOT/'tools/audit_builtin094.py').read_text()
exec(compile(helper[:helper.index('b=Bundle(a.baseline)')],'bundle_helpers','exec'))
from UnityPy.helpers.ResourceReader import get_resource_data
from UnityPy.helpers.MeshHelper import MeshHandler

class FinishBundle(Bundle):
 def identity(self,i):
  if i and self.objects[i].type.name=='Material':return 'Material:'+self.tree(i)['m_Name']
  value=super().identity(i)
  return value.replace('_casingblend098','') if value else value

b,c=FinishBundle(a.baseline),FinishBundle(a.candidate)
checks=[];details={}
def record(ok,label,**data): checks.append(dict(passed=bool(ok),check=label,**data))
def cls(bundle,o):return bundle.tree(bundle.tree(o.path_id)['m_Script']['m_PathID'])['m_ClassName']
def normtree(bundle,o):
 t=copy.deepcopy(bundle.tree(o.path_id))
 if o.type.name=='Texture2D':
  t.pop('m_StreamData',None);t['image_sha256']=sha(o.read().get_image_data())
 if o.type.name=='AudioClip':
  r=t.pop('m_Resource');t['audio_sha256']=sha(get_resource_data(r['m_Source'],o.assets_file,r['m_Offset'],r['m_Size']))
 if o.type.name=='Mesh' and 'm_StreamData' in t:
  r=t.pop('m_StreamData')
  t['exact_stream_sha256']=sha(get_resource_data(r['path'],o.assets_file,r['offset'],r['size'])) if r['size'] else None
 return bundle.norm(t)

# Every gameplay/script domain is exact; visual reference tables are checked
# through native lifecycle and the explicit material/mesh assertions below.
excluded={'MaterialSet','ExplosionModelHandlerProxy'}
for kind in ['MonoBehaviour','BoxCollider','MeshCollider','CapsuleCollider','SphereCollider','Light','AudioSource','AudioClip','AnimationClip','AnimatorController','Animator','Shader']:
 def rows(bundle):
  return collections.Counter(digest(normtree(bundle,o)) for o in bundle.env.objects if o.type.name==kind and not(kind=='MonoBehaviour' and cls(bundle,o) in excluded))
 x,y=rows(b),rows(c);record(x==y,kind+' exact protected content',removed=sum((x-y).values()),added=sum((y-x).values()))

oldtex={b.tree(o.path_id)['m_Name']:normtree(b,o) for o in b.env.objects if o.type.name=='Texture2D'}
newtex={c.tree(o.path_id)['m_Name']:normtree(c,o) for o in c.env.objects if o.type.name=='Texture2D'}
record(all(newtex.get(n)==t for n,t in oldtex.items() if n not in {'5AT_detail_albedo','5AT_detail_normal'}),'all existing textures exact except the two replaced detail tiles')
record(set(oldtex)-set(newtex)=={'5AT_detail_albedo','5AT_detail_normal'},'only superseded detail tiles omitted')
record(set(newtex)-set(oldtex)=={'5AT098_detail_albedo','5AT098_detail_normal'},'only two declared 512 detail tiles added')
for n in set(newtex)-set(oldtex):record(newtex[n]['m_Width']==512 and newtex[n]['m_Height']==512,'512 detail tile '+n)

def meshes(bundle):
 out=collections.defaultdict(list)
 refs={}
 for f in bundle.env.objects:
  if f.type.name=='MeshFilter':
   t=bundle.tree(f.path_id);path=bundle.pathgo(bundle.goid(f.path_id))
   if '/boiler_fittings@' in path:refs[t['m_Mesh']['m_PathID']]='boiler_fittings_nativeLOD0' if '/native_state_slot_' in path else None
   if '/chimney@' in path:refs[t['m_Mesh']['m_PathID']]='chimney_nativeLOD0' if '/native_state_slot_' in path else None
   if '/Six small cladding captive fixings@' in path:refs[t['m_Mesh']['m_PathID']]='CladdingFastener_slot_'+path.split('native_state_slot_')[1].split('_')[0]
 for o in bundle.env.objects:
  if o.type.name!='Mesh':continue
  t=normtree(bundle,o);name=refs.get(o.path_id) or t['m_Name'].replace('_casingblend098','')
  if name.startswith('damage_mesh_'):name='damage_mesh';t['m_Name']=name
  else:t['m_Name']=name
  out[name].append((o,t))
 return out
old,new=meshes(b),meshes(c)
for name,items in old.items():
 if name.startswith('chimney') or name.startswith('boiler_fittings'):
  record(len(items)==len(new.get(name,[])), 'casing mesh instances retained '+name)
  for (bo,bt),(co,ct) in zip(items,new.get(name,[])):
   bm,cm=MeshHandler(bo.read()),MeshHandler(co.read());bm.process();cm.process()
   for channel in range(8):
    attr='m_UV'+str(channel);uv=getattr(bm,attr,[]) or [];cv=getattr(cm,attr,[]) or []
    record([tuple(v)+(0,)*(4-len(v)) for v in cv[:len(uv)]]==[tuple(v)+(0,)*(4-len(v)) for v in uv], 'original UV coordinates retained with zero padding '+name+' '+str(channel))
 else:
  record(collections.Counter(digest(t) for _,t in items)==collections.Counter(digest(t) for _,t in new.get(name,[])), 'protected mesh exact '+name)
record(set(new)-set(old)=={'CladdingFastener_slot_0','CladdingFastener_slot_1'},'only six fixing mesh added as two native material leaves')

allowed={'_DetailAlbedoMap','_DetailNormalMap','_DetailNormalMapScale'}
def material_rows(bundle):
 return {bundle.tree(o.path_id)['m_Name']:normtree(bundle,o) for o in bundle.env.objects if o.type.name=='Material'}
om,nm=material_rows(b),material_rows(c)
for name,t in om.items():
 u=copy.deepcopy(nm.get(name));t=copy.deepcopy(t)
 if name in {'5AT_engine_surface','5AT_tender_surface','SOL_Sandblasted_engine','SOL_Sandblasted_tender','SOL_Exploded_5AT_engine_surface','SOL_Exploded_5AT_tender_surface'}:
  for q in [t,u]:
   if q:
    for values in q['m_SavedProperties'].values():
     if isinstance(values,list):values[:]=[row for row in values if row[0] not in allowed]
 record(t==u,'existing material protected properties '+name)
added=set(nm)-set(om)
record(all(n.startswith(('5AT098_','SOL_Exploded_5AT098_','098_','SOL_Exploded_098_')) for n in added),'new materials restricted to declared fixed hardware',names=sorted(added))
for name in added:record(nm[name]['m_Shader'] in {t['m_Shader'] for t in om.values()},'hardware uses existing native shader '+name)
for name in ['Wardale5ATPaints.dll','Info.json']:
 record((a.baseline.parent/name).read_bytes()==(a.candidate.parent/name).read_bytes(),'exact runtime or UMM identity '+name)
for path in (a.baseline.parent/'BuiltinPaints').rglob('*'):
 if path.is_file():record(path.read_bytes()==(a.candidate.parent/'BuiltinPaints'/path.relative_to(a.baseline.parent/'BuiltinPaints')).read_bytes(),'exact paint file '+str(path.relative_to(a.baseline.parent)))
report=dict(baseline_sha256=sha(a.baseline.read_bytes()),candidate_sha256=sha(a.candidate.read_bytes()),checks=len(checks),failures=sum(not x['passed'] for x in checks),results=checks)
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['checks','failures','candidate_sha256']}))
for x in checks:
 if not x['passed']:print(json.dumps(x))
sys.exit(bool(report['failures']))
