"""Compare protected serialized content and validate optional built-in skin data."""
from pathlib import Path
import argparse, collections, hashlib, json, struct, sys, re
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/asset_reader'))
import UnityPy
p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('candidate',type=Path);p.add_argument('--out',type=Path,required=True)
a=p.parse_args();checks=[]
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(value):return sha(json.dumps(value,sort_keys=True,default=lambda b:bytes(b).hex()).encode())
def check(ok,label):checks.append({'passed':bool(ok),'check':label})
class Bundle:
 def __init__(self,path):
  self.path=path;self.env=UnityPy.load(str(path));self.objects={o.path_id:o for o in self.env.objects};self.t={};self.names={}
 def tree(self,i):
  if i not in self.t:self.t[i]=self.objects[i].read_typetree()
  return self.t[i]
 def comps(self,g):return [x['component']['m_PathID'] for x in self.tree(g)['m_Component']]
 def goid(self,i):return self.tree(i).get('m_GameObject',{}).get('m_PathID',0)
 def pathgo(self,g):
  d=self.tree(g);t=self.tree(next(c for c in self.comps(g) if self.objects[c].type.name in ['Transform','RectTransform']));parent=t['m_Father']['m_PathID']
  return (self.pathgo(self.goid(parent))+'/' if parent else '')+d['m_Name']+'@'+digest([t['m_LocalPosition'],t['m_LocalRotation'],t['m_LocalScale']])[:12]
 def identity(self,i):
  if not i:return None
  if i in self.names:return self.names[i]
  o=self.objects[i];d=self.tree(i);kind=o.type.name
  if kind=='GameObject':v=self.pathgo(i)
  elif kind=='MonoScript':v=d['m_ClassName']+'@'+d['m_AssemblyName']
  elif kind=='Texture2D':v=d['m_Name']+'@'+sha(o.read().get_image_data())
  elif kind=='Material':v=d['m_Name']+'@'+digest(self.norm(d['m_SavedProperties']))
  elif self.goid(i):
   cls=self.tree(d['m_Script']['m_PathID'])['m_ClassName'] if kind=='MonoBehaviour' else kind
   extra={k:self.norm(d[k]) for k in ['OriginalMaterial','targetArea'] if k in d}
   v=cls+'@'+self.pathgo(self.goid(i))+'@'+digest(extra)
  elif kind=='Mesh' and re.fullmatch(r'damage_mesh_[0-9a-f]{32}',d.get('m_Name','')):
   v='damage_mesh_geometry@'+digest(self.norm({k:v for k,v in d.items() if k!='m_Name'}))
  else:v=d.get('m_Name') or d.get('id') or d.get('ID') or kind
  self.names[i]=kind+':'+v;return self.names[i]
 def norm(self,v):
  if isinstance(v,dict):
   if set(v)=={'m_FileID','m_PathID'}:return self.identity(v['m_PathID']) if not v['m_FileID'] else v
   return {k:self.norm(x) for k,x in v.items()}
  if isinstance(v,list):return [self.norm(x) for x in v]
  return v
 def inventory(self,kind):
  rows=collections.Counter()
  for o in self.env.objects:
   if o.type.name!=kind:continue
   d=self.tree(o.path_id)
   if kind=='Texture2D':
    value={k:d.get(k) for k in ['m_Name','m_Width','m_Height','m_TextureFormat','m_ColorSpace','m_MipCount']};value['image']=sha(o.read().get_image_data())
   else:
    value=self.norm(d)
    if kind=='Mesh' and re.fullmatch(r'damage_mesh_[0-9a-f]{32}',d.get('m_Name','')):value['m_Name']='damage_mesh_generated_GUID'
    if kind=='MonoBehaviour' and self.tree(d['m_Script']['m_PathID'])['m_ClassName']=='CustomCarPack':value.pop('Version',None)
   rows[digest(value)]+=1
  return rows
b=Bundle(a.baseline);c=Bundle(a.candidate);details={'normalization_note':'Random GUID suffixes on generated damage_mesh assets normalized; complete geometry/channel data and referenced geometry identity still compared.'}
for kind in ['Mesh','Texture2D','AnimationClip','AnimatorController','Animator','Transform','MeshFilter','MeshRenderer','Material','MonoBehaviour','BoxCollider','MeshCollider','SphereCollider','CapsuleCollider','Light']:
 old,new=b.inventory(kind),c.inventory(kind)
 check(old==new,kind+' complete normalized content unchanged except pack version')
 details[kind]={'baseline':sum(old.values()),'candidate':sum(new.values()),'removed':sum((old-new).values()),'added':sum((new-old).values())}
 if kind=='Mesh' and old!=new:
  old_meshes={b.tree(o.path_id)['m_Name']:b.norm(b.tree(o.path_id)) for o in b.env.objects if o.type.name=='Mesh'}
  new_meshes={c.tree(o.path_id)['m_Name']:c.norm(c.tree(o.path_id)) for o in c.env.objects if o.type.name=='Mesh'}
  details['mesh_differences']=[{'name':name,'fields':[k for k in old_meshes[name] if old_meshes[name].get(k)!=new_meshes[name].get(k)]} for name in old_meshes.keys()&new_meshes.keys() if old_meshes[name]!=new_meshes[name]]
  details['removed_mesh_names']=sorted(old_meshes.keys()-new_meshes.keys());details['added_mesh_names']=sorted(new_meshes.keys()-old_meshes.keys())
pack=a.candidate.parent
configs=list((pack/'BuiltinPaints').rglob('skin.json'))
check(len(configs)==6,'six standard skin definitions, three existing themes and two canonical IDs')
for config in configs:
 d=json.loads(config.read_text());group='tender' if d['CarId']=='PROTO5AT_tender' else 'engine'
 check(d['Name'] in ['DVRT','DVRT_New','Null'] and d['CarId'] in ['PROTO5AT','PROTO5AT_tender'] and d['BaseTheme']=='DVRT','standard identity '+config.parent.name)
 prefix='PROTO 5AT/Assets/5AT/Textures' if d['Name']=='DVRT_New' else 'PROTO 5AT/Assets/5AT/BaseLiveries/DVRT' if d['Name']=='DVRT' else 'textures/native_states_uv2_2k/SOL_Sandblasted'
 for channel in ['albedo','metallic','normal']:
  name=f'5AT_{group}_{channel}.png';png=(config.parent/name).read_bytes()
  check(struct.unpack('>II',png[16:24])==(2048,2048),'2K '+config.parent.name+'/'+name)
  check(png==(ROOT/prefix/name).read_bytes(),'exact native source PNG '+config.parent.name+'/'+name)
info=json.loads((pack/'Info.json').read_text())
check(info['Version']=='0.9.4' and info['Requirements']==['DVCustomCarLoader','DVCustomLicenses'],'0.9.4 retains existing requirements')
report={'baseline':str(a.baseline),'candidate':str(a.candidate),'baseline_sha256':sha(a.baseline.read_bytes()),'candidate_sha256':sha(a.candidate.read_bytes()),'checks':len(checks),'failures':sum(not x['passed'] for x in checks),'details':details,'results':checks}
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['checks','failures','details']},indent=2));sys.exit(bool(report['failures']))
