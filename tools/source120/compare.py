from pathlib import Path
import sys,json,hashlib,collections,numpy as np
R=Path(__file__).resolve().parents[2];W=Path('B:/GitHub repo/ccl_5AT/work/source-1.2')
sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
class Snapshot:
 def __init__(self,path):
  self.env=UnityPy.load(str(path));self.o={x.path_id:x for x in self.env.objects};self.cache={};self.paths={};self.ident={};self.go_tr={}
  for i,o in self.o.items():
   if o.type.name in {'Transform','RectTransform'}:self.go_tr[self.t(i)['m_GameObject']['m_PathID']]=i
 def t(self,i):
  if i not in self.cache:self.cache[i]=self.o[i].read_typetree()
  return self.cache[i]
 def path(self,go):
  if go not in self.paths:
   tr=self.t(self.go_tr[go]);parent=tr['m_Father']['m_PathID'];name=self.t(go)['m_Name']
   if parent:
    pt=self.t(parent);sib=[p['m_PathID'] for p in pt['m_Children']].index(self.go_tr[go]);name=self.path(pt['m_GameObject']['m_PathID'])+'/'+str(sib)+':'+name
   self.paths[go]=name
  return self.paths[go]
 def shader(self,i):return self.t(i).get('m_ParsedForm',{}).get('m_Name',self.t(i).get('m_Name'))
 def identity(self,i):
  if i==0:return 'null'
  if i in self.ident:return self.ident[i]
  o=self.o[i];t=self.t(i);kind=o.type.name
  if kind=='GameObject':s='GO:'+self.path(i)
  elif kind=='MonoScript':s='SCRIPT:'+t['m_AssemblyName']+':'+t['m_ClassName']
  elif t.get('m_GameObject',{}).get('m_PathID'):
   go=t['m_GameObject']['m_PathID'];comps=[x['component']['m_PathID'] for x in self.t(go)['m_Component']];s='COMP:'+self.path(go)+':'+str(comps.index(i))+':'+kind
  elif kind=='Shader':s='SHADER:'+self.shader(i)
  elif kind=='Texture2D':s='TEX:'+t['m_Name']+':'+hashlib.sha256(o.read().get_image_data()).hexdigest()
  elif kind=='Material':s='MAT:'+t['m_Name']+':'+hashlib.sha256(json.dumps(self.canon(t['m_SavedProperties']),sort_keys=True).encode()).hexdigest()
  else:s=kind+':'+t.get('m_Name','')
  self.ident[i]=s;return s
 def canon(self,x):
  if isinstance(x,dict):
   if set(x)=={'m_FileID','m_PathID'}:return self.identity(x['m_PathID']) if x['m_FileID']==0 else ('BUILTIN:'+str(x['m_PathID']))
   return {k:self.canon(v) for k,v in x.items() if k not in {'m_CorrespondingSourceObject','m_PrefabInstance','m_PrefabAsset','m_ObjectHideFlags','m_EditorHideFlags','m_EditorClassIdentifier'}}
  if isinstance(x,(list,tuple)):
   if x and all(isinstance(v,(list,tuple)) and len(v)==2 and isinstance(v[0],str) for v in x):return {k:self.canon(v) for k,v in x}
   return [self.canon(v) for v in x]
  if isinstance(x,str) and x[:1] in '[{':
   try:return self.canon(json.loads(x))
   except (ValueError,TypeError):pass
  return x

def diff(a,b,path='',out=None):
 if out is None:out=[]
 if type(a)!=type(b):
  if isinstance(a,(int,float)) and isinstance(b,(int,float)) and abs(a-b)<1e-5:return out
  out.append([path,str(a)[:180],str(b)[:180]]);return out
 if isinstance(a,dict):
  for k in sorted(set(a)|set(b)):
   if k not in a or k not in b:out.append([path+'.'+k,'missing' if k not in a else str(a[k])[:120],'missing' if k not in b else str(b[k])[:120]])
   else:diff(a[k],b[k],path+'.'+k,out)
 elif isinstance(a,list):
  if len(a)!=len(b):out.append([path+'.length',len(a),len(b)])
  else:
   for i,(x,y) in enumerate(zip(a,b)):diff(x,y,path+'['+str(i)+']',out)
 elif isinstance(a,float):
  if abs(a-b)>1e-5*max(1,abs(a)):out.append([path,a,b])
 elif a!=b:out.append([path,str(a)[:180],str(b)[:180]])
 return out

def main():
 a=Snapshot(R/'build_out/release120/Wardale 5AT/ccl_bundle');b=Snapshot(W/'roundtrip-verified/Wardale 5AT/ccl_bundle')
 report=dict(old_types=collections.Counter(o.type.name for o in a.o.values()),new_types=collections.Counter(o.type.name for o in b.o.values()),records=[],missing=[],textures=[],meshes=[])
 index={b.identity(i):i for i,o in b.o.items() if o.type.name in {'GameObject','Transform','RectTransform','MonoBehaviour','MeshFilter','MeshRenderer','AudioSource','BoxCollider','MeshCollider','CapsuleCollider','LODGroup','Animator','Light','AnimationClip','AnimatorController'}}
 for i,o in a.o.items():
  if o.type.name not in {'GameObject','Transform','RectTransform','MonoBehaviour','MeshFilter','MeshRenderer','AudioSource','BoxCollider','MeshCollider','CapsuleCollider','LODGroup','Animator','Light','AnimationClip','AnimatorController'}:continue
  key=a.identity(i)
  if key not in index:report['missing'].append(key);continue
  j=index[key];x=a.canon(a.t(i));y=b.canon(b.t(j))
  changes=diff(x,y)
  if changes:report['records'].append(dict(key=key,type=o.type.name,changes=changes[:100],change_count=len(changes)))
 oldtex={a.identity(i):i for i,o in a.o.items() if o.type.name=='Texture2D'};newtex={b.identity(i):i for i,o in b.o.items() if o.type.name=='Texture2D'}
 for key,i in oldtex.items():
  j=newtex.get(key);report['textures'].append(dict(name=a.t(i)['m_Name'],payload_exact=j is not None,old_readable=a.t(i)['m_IsReadable'],new_readable=b.t(j)['m_IsReadable'] if j else None))
 for i,o in a.o.items():
  if o.type.name!='MeshFilter':continue
  key=a.identity(i)
  if key not in index:continue
  mi=a.t(i)['m_Mesh']['m_PathID'];mj=b.t(index[key])['m_Mesh']['m_PathID']
  if mi not in a.o or mj not in b.o:continue
  ah=MeshHandler(a.o[mi].read());bh=MeshHandler(b.o[mj].read());ah.process();bh.process();changes=[]
  for attr in ['m_Vertices','m_Normals','m_Tangents','m_UV0','m_UV1','m_UV2','m_UV3']:
   av=np.asarray(getattr(ah,attr) or []);bv=np.asarray(getattr(bh,attr) or []);
   if av.shape!=bv.shape or av.size and not np.allclose(av,bv,atol=1e-6,rtol=1e-6):changes.append(attr)
  af=[np.asarray(t).tolist() for t in ah.get_triangles()];bf=[np.asarray(t).tolist() for t in bh.get_triangles()]
  if af!=bf:changes.append('triangles')
  if changes:report['meshes'].append(dict(path=key,changes=changes))
 (W/'roundtrip-comparison.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 print(json.dumps({k:(len(v) if isinstance(v,list) else v) for k,v in report.items()},indent=2));print('differences',[(r['type'],r['key'],r['change_count']) for r in report['records'][:12]])
if __name__=='__main__':main()
