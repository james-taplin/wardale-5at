"""Read-only installed casing inventory; never changes bundles or model source."""
from pathlib import Path
import collections, json, math, sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/asset_reader'))
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
path=Path(sys.argv[1]) if len(sys.argv)>1 else Path(r'B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT/ccl_bundle')
out=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'reference/cp59_casings/inspection_inventory.json'
env=UnityPy.load(str(path));objs={o.path_id:o for o in env.objects};cache={}
def tree(pid):
 if pid not in cache:cache[pid]=objs[pid].read_typetree()
 return cache[pid]
def ref(x):return x['m_PathID']
def components(go):return [ref(x['component']) for x in tree(go)['m_Component']]
def transform(go):return next(c for c in components(go) if objs[c].type.name=='Transform')
def matrix(t):
 d=tree(t);q=d['m_LocalRotation'];x,y,z,w=(q[k] for k in 'xyzw');r=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
 m=np.eye(4);m[:3,:3]=r@np.diag([d['m_LocalScale'][k] for k in 'xyz']);m[:3,3]=[d['m_LocalPosition'][k] for k in 'xyz']
 return matrix(ref(d['m_Father']))@m if ref(d['m_Father']) else m
def gopath(go):
 t=tree(transform(go));parent=ref(t['m_Father']);return (gopath(ref(tree(parent)['m_GameObject']))+'/' if parent else '')+tree(go)['m_Name']
rows=[];alpha=math.atan2(.133,3.150);s,c=math.sin(alpha),math.cos(alpha)
for o in env.objects:
 if o.type.name!='MeshFilter':continue
 d=tree(o.path_id);go=ref(d['m_GameObject']);name=gopath(go)
 if 'chassis_' not in name:continue
 mesh=objs[ref(d['m_Mesh'])];mh=MeshHandler(mesh.read());mh.process();v=np.array(mh.m_Vertices);v=np.c_[v,np.ones(len(v))]@matrix(transform(go)).T;v=v[:,:3]
 # Same closed lathe component retains seams as coincident positions. Weld only
 # for connectivity analysis; production vertex data is left exactly as read.
 keys=[tuple(np.round(p,5)) for p in v];unique={};parent=list(range(len(v)))
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 def join(a,b):parent[find(a)]=find(b)
 for i,k in enumerate(keys):
  if k in unique:join(i,unique[k])
  else:unique[k]=i
 tris=np.array(mh.m_IndexBuffer).reshape(-1,3)
 for a,b,k in tris:join(a,b);join(a,k)
 comps=collections.defaultdict(list)
 for i,tri in enumerate(tris):comps[find(int(tri[0]))].append(i)
 details=[]
 for ts in comps.values():
  ix=np.unique(tris[ts]);p=v[ix];t=p[:,2]*c+(p[:,1]-.940)*s;n=(p[:,1]-.940)*c-p[:,2]*s
  if t.min()<4.140 or t.max()>5.240 or n.min()<.187 or n.max()>.610:continue
  pt=v[tris[ts]];at=pt[:,:,2]*c+(pt[:,:,1]-.940)*s
  rear=np.array(ts)[np.all(at<4.176,axis=1)];ri=np.unique(tris[rear]);rp=v[ri]
  rt=rp[:,2]*c+(rp[:,1]-.940)*s;rn=(rp[:,1]-.940)*c-rp[:,2]*s
  aligned=n.max()<.550;cx=1.070 if aligned else (.900 if np.abs(p[:,0]).max()<1.075 else 1.062);cn=.365100506 if aligned else .433
  details.append(dict(triangles=len(ts),vertices=len(ix),bounds=[p.min(0).tolist(),p.max(0).tolist()],axisBounds=[float(t.min()),float(t.max())],normalBounds=[float(n.min()),float(n.max())],lateralBounds=[float(np.abs(p[:,0]).min()),float(np.abs(p[:,0]).max())],alignedToSpindle=bool(aligned),nominalLateralCentre=cx,nominalNormalCentre=cn,rearTriangles=len(rear),rearAxisValues=sorted(set(round(float(q),6) for q in rt)),rearRadiusValues=sorted(set(round(float(q),6) for q in np.sqrt((np.abs(rp[:,0])-cx)**2+(rn-cn)**2)))))
 rows.append(dict(path=name,mesh=tree(mesh.path_id)['m_Name'],components=details))
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
