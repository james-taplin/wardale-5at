"""Read-only 0.9.2/candidate casing and protected-geometry audit."""
from pathlib import Path
import argparse, collections, hashlib, json, math, sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/asset_reader'))
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('baseline',type=Path);parser.add_argument('candidate',type=Path)
parser.add_argument('--report-dir',type=Path,default=ROOT/'reference/cp59_casings/audit')
args=parser.parse_args();args.report_dir.mkdir(parents=True,exist_ok=True)
checks=[];details={}
def check(ok,label):
 checks.append({'passed':bool(ok),'check':label})
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,default=lambda b:bytes(b).hex()).encode()).hexdigest()
class Bundle:
 def __init__(self,path):
  self.env=UnityPy.load(str(path));self.objects={o.path_id:o for o in self.env.objects};self.cache={};self.mcache={};self.pcache={}
 def tree(self,pid):
  if pid not in self.cache:self.cache[pid]=self.objects[pid].read_typetree()
  return self.cache[pid]
 def ref(self,ref):return ref['m_PathID']
 def comps(self,go):return [self.ref(x['component']) for x in self.tree(go)['m_Component']]
 def trans(self,go):return next(c for c in self.comps(go) if self.objects[c].type.name=='Transform')
 def path(self,go):
  if go not in self.pcache:
   t=self.tree(self.trans(go));p=self.ref(t['m_Father']);self.pcache[go]=(self.path(self.ref(self.tree(p)['m_GameObject']))+'/' if p else '')+self.tree(go)['m_Name']
  return self.pcache[go]
 def matrix(self,t):
  if t not in self.mcache:
   d=self.tree(t);q=d['m_LocalRotation'];x,y,z,w=(q[k] for k in 'xyzw');r=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
   m=np.eye(4);m[:3,:3]=r@np.diag([d['m_LocalScale'][k] for k in 'xyz']);m[:3,3]=[d['m_LocalPosition'][k] for k in 'xyz'];p=self.ref(d['m_Father']);self.mcache[t]=self.matrix(p)@m if p else m
  return self.mcache[t]
 def norm(self,v):
  if isinstance(v,dict):
   if set(v)=={'m_FileID','m_PathID'}:
    obj=self.objects.get(v['m_PathID']) if not v['m_FileID'] else None
    if obj:
     d=self.tree(obj.path_id);return {'type':obj.type.name,'name':d.get('m_Name') or d.get('ID') or d.get('id') or (self.path(self.ref(d['m_GameObject'])) if d.get('m_GameObject',{}).get('m_PathID') else '')}
    return {'external':v['m_FileID'],'null':not v['m_PathID']}
   return {k:self.norm(x) for k,x in v.items()}
  if isinstance(v,list):return [self.norm(x) for x in v]
  return v
 def meshfilters(self):
  out={};groups=collections.defaultdict(list)
  for o in self.env.objects:
   if o.type.name!='MeshFilter':continue
   d=self.tree(o.path_id);go=self.ref(d['m_GameObject']);mpid=self.ref(d['m_Mesh']);path=self.path(go)
   # The authorized lighting fix reparents the same lens under an identity
   # native distance gate. Preserve its logical mesh identity across that move.
   path=path.replace('/5AT lighting/Cab light distance gate/Cab lamp live lens','/5AT lighting/Cab lamp live lens')
   groups[path].append({'go':go,'mesh':mpid,'meshRef':d['m_Mesh']})
  for path,rows in groups.items():
   for row in rows:
    mesh_name=self.tree(row['mesh']).get('m_Name','') if not row['meshRef']['m_FileID'] else str(row['meshRef'])
    key=path if len(rows)==1 else path+' [pose '+digest(self.matrix(self.trans(row['go'])).tolist())[:12]+' mesh '+mesh_name+']'
    if key in out:raise AssertionError('Ambiguous mesh identity at '+key)
    out[key]=row
  return out
 def processed(self,row):
  m=MeshHandler(self.objects[row['mesh']].read());m.process();return m
 def world(self,row,m):
  v=np.array(m.m_Vertices);return (np.c_[v,np.ones(len(v))]@self.matrix(self.trans(row['go'])).T)[:,:3]
 def inventory(self,kind):
  rows=collections.Counter()
  for o in self.env.objects:
   if o.type.name!=kind:continue
   d=self.tree(o.path_id)
   if kind=='Texture2D':
    value={k:d.get(k) for k in ('m_Name','m_Width','m_Height','m_TextureFormat','m_ColorSpace','m_MipCount')};value['imageBytes']=hashlib.sha256(o.read().get_image_data()).hexdigest()
   else:value=self.norm(d)
   rows[(d.get('m_Name',''),digest(value))]+=1
  return rows
old=Bundle(args.baseline);new=Bundle(args.candidate)
for kind in ['Texture2D','AnimationClip','AnimatorController','Animator']:
 a,b=old.inventory(kind),new.inventory(kind);check(a==b,kind+' complete data retained');details[kind]={'baseline':sum(a.values()),'candidate':sum(b.values()),'removed':sum((a-b).values()),'added':sum((b-a).values())}
a,b=old.meshfilters(),new.meshfilters();check(set(a)==set(b),'Every MeshFilter hierarchy identity retained')
gear_words=('connecting_rod','coupling_rod','crosshead_piston','valve_spindle','eccentric_rod','radius_rod','combination_lever','union_link','lifting_link','expansion_link','reverse_arm','reach_rod','wheelset','leading_bogie')
changed=[];gear=0
for path in sorted(set(a)&set(b)):
 if a[path]['meshRef']['m_FileID'] or b[path]['meshRef']['m_FileID']:
  check(a[path]['meshRef']==b[path]['meshRef'],'Native built-in mesh reference retained: '+path)
  continue
 x,y=old.tree(a[path]['mesh']),new.tree(b[path]['mesh']);keys=('m_VertexData','m_IndexBuffer','m_SubMeshes')
 same=all(x.get(k)==y.get(k) for k in keys)
 if any(word in path for word in gear_words):
  gear+=1;check(same,'Moving gear/bogie mesh raw bytes retained: '+path)
  check(np.array_equal(old.matrix(old.trans(a[path]['go'])),new.matrix(new.trans(b[path]['go']))),'Moving gear/bogie transform retained: '+path)
 if not same:
  changed.append(path);check('/chassis_L/' in path or '/chassis_R/' in path,'Geometry edit restricted to static chassis casing channel data: '+path)
details['movingGearMeshes']=gear;details['changedMeshPaths']=changed
alpha=math.atan2(.133,3.150);axis=np.array([0,math.sin(alpha),math.cos(alpha)]);normal=np.array([0,math.cos(alpha),-math.sin(alpha)]);base=np.array([0,.940,0]);entry_normal=.365100506
def coords(v):return (v-base)@axis,(v-base)@normal
def point(x,t,n):return base+np.array([x,0,0])+axis*t+normal*n
for path,row in a.items():
 if '/valve_spindle_' not in path or 'Visual LOD' in path:continue
 m=old.processed(row);v=old.world(row,m);t,n=coords(v);tip=t>t.max()-.050;normal_center=(n[tip].min()+n[tip].max())*.5;x_center=(v[tip,0].min()+v[tip,0].max())*.5
 details.setdefault('spindleAxes',[]).append({'path':path,'normalCentre':float(normal_center),'lateralCentre':float(x_center),'diameter':float(n[tip].max()-n[tip].min()),'boreNormalCentre':entry_normal,'boreDiameter':.090})
 check(abs(normal_center-entry_normal)<.000002,'Installed actual spindle normal centre matches bore axis: '+path)
 check(abs(abs(x_center)-1.070)<.000002,'Installed actual spindle lateral centre matches bore axis: '+path)
 check(abs((n[tip].max()-n[tip].min())-.064)<.000002,'Installed actual spindle diameter64 mm: '+path)
def connected(m,v):
 tris=np.array(m.m_IndexBuffer).reshape(-1,3);parent=list(range(len(v)));weld={}
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 def join(a,b):parent[find(int(a))]=find(int(b))
 for i,p in enumerate(v):
  k=tuple(np.round(p,5))
  if k in weld:join(i,weld[k])
  else:weld[k]=i
 for tri in tris:join(tri[0],tri[1]);join(tri[0],tri[2])
 groups=collections.defaultdict(list)
 for tri in tris:groups[find(int(tri[0]))].append(tuple(int(i) for i in tri))
 return list(groups.values())
def chest_groups(m,v,aligned=False):
 out=[]
 for tris in connected(m,v):
  p=v[np.unique(tris)];t,n=coords(p);x=np.abs(p[:,0])
  shift=entry_normal-.433 if aligned else 0
  if t.min()>=4.140 and t.max()<=5.240 and t.max()-t.min()>1.0 and n.min()>=.255+shift and n.max()<=.610+shift and n.max()-n.min()>.250 and x.min()>.720 and x.max()<1.250:out.append(tris)
 return out
def hits(v,tris,origin,stop=.110):
 # Vectorized Moller-Trumbore, with a finite segment along the unchanged spindle axis.
 p=v[tris];e1=p[:,1]-p[:,0];e2=p[:,2]-p[:,0];h=np.cross(axis,e2);det=np.einsum('ij,ij->i',e1,h);valid=np.abs(det)>1e-11;f=np.divide(1,det,out=np.zeros_like(det),where=valid);s=origin-p[:,0];u=f*np.einsum('ij,ij->i',s,h);q=np.cross(s,e1);w=f*(q@axis);distance=f*np.einsum('ij,ij->i',e2,q)
 return bool(np.any(valid&(u>=-1e-6)&(w>=-1e-6)&(u+w<=1+1e-6)&(distance>=0)&(distance<=stop)))
casings=[]
for path in sorted(p for p in a if ('/chassis_L/' in p or '/chassis_R/' in p) and 'slot_0_' in p):
 om,nm=old.processed(a[path]),new.processed(b[path]);ov=old.world(a[path],om);nv=new.world(b[path],nm)
 original_groups=chest_groups(om,ov);check(len(original_groups)==2,'Baseline reproduces two closed valve casings: '+path)
 final_groups=chest_groups(nm,nv,True);check(len(final_groups)==1,'Exactly one surviving valve casing: '+path)
 count=om.m_VertexCount
 for attr in ['m_Normals','m_Tangents']+[f'm_UV{i}' for i in range(8)]:
  x=getattr(om,attr,None);y=getattr(nm,attr,None)
  check(x==y[:count] if x else not y,'Original channel prefix retained: '+path+' '+attr)
 oldtris=np.array(om.m_IndexBuffer).reshape(-1,3);newtris=np.array(nm.m_IndexBuffer).reshape(-1,3)
 oldset={tuple(int(i) for i in tri) for tri in oldtris};newoldset={tuple(int(i) for i in tri) for tri in newtris if max(tri)<count};removed=oldset-newoldset
 allowed={tri for group in original_groups for tri in group};check(removed<=allowed,'Removed triangles belong only to original valve casing components: '+path)
 check(newoldset<=oldset,'No unrelated original triangle indices changed: '+path)
 oldChannels=old.tree(a[path]['mesh'])['m_VertexData']['m_Channels'];newChannels=new.tree(b[path]['mesh'])['m_VertexData']['m_Channels'];check(oldChannels==newChannels,'Original vertex channel formats/dimensions retained: '+path)
 side=-1 if '/chassis_L/' in path else 1
 original_groups.sort(key=lambda ts:np.abs(ov[np.unique(ts),0]).mean());retained_indices=set(np.unique(original_groups[1]));shift=np.array([side*.008,0,0])+normal*(entry_normal-.433)
 non_casing=[i for i in range(count) if i not in retained_indices]
 check(np.array_equal(nv[:count][non_casing],ov[non_casing]),'Every other static vertex unchanged exactly: '+path)
 error=max(np.linalg.norm(nv[i]-ov[i]-shift) for i in retained_indices);check(error<.000002,'Only retained casing aligns 8 mm outboard /67.899494 mm along cylinder normal; max error '+str(error)+': '+path)
 check(hits(ov,oldtris,point(side*1.070,4.120,entry_normal)),'Baseline reproduces blocked spindle entrance: '+path)
 for k in range(36):
  angle=2*math.pi*k/36;radial=np.array([math.cos(angle),0,0])+normal*math.sin(angle)
  check(not hits(nv,newtris,point(side*1.070,4.120,entry_normal)+radial*.033),'64 mm spindle clears aperture by radial test '+str(k)+': '+path)
  check(hits(nv,newtris,point(side*1.070,4.120,entry_normal)+radial*.055),'Annular rear head remains around aperture at radial test '+str(k)+': '+path)
 casings.append({'path':path,'baselineCasings':len(original_groups),'candidateCasings':len(final_groups),'removedTriangles':len(removed),'oldVertices':count,'newVertices':nm.m_VertexCount})
check(len(casings)==6,'Both sides and all three LOD casing apertures audited')
details['casings']=casings
failures=sum(not c['passed'] for c in checks);report={'baseline':str(args.baseline),'candidate':str(args.candidate),'baselineSha256':hashlib.sha256(args.baseline.read_bytes()).hexdigest(),'candidateSha256':hashlib.sha256(args.candidate.read_bytes()).hexdigest(),'checks':len(checks),'failures':failures,'details':details,'results':checks}
(args.report_dir/'report.json').write_text(json.dumps(report,indent=2));(args.report_dir/'checks.txt').write_text('\n'.join(('PASS ' if c['passed'] else 'FAIL ')+c['check'] for c in checks)+f'\nChecks: {len(checks)}; failures: {failures}\n')
print(json.dumps({k:v for k,v in report.items() if k!='results'},indent=2));sys.exit(1 if failures else 0)
