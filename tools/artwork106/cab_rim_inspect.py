import json,numpy as np
from pathlib import Path
p=Path(r'B:\GitHub repo\ccl_5AT\reference\cp106_artwork\cab\control_bevel\bac89f1f40f37dce-input.json');d=json.loads(p.read_text());a=d['-7255744231016673442_1.0,1.0,1.0'];v=np.asarray(a['attrs']['0']);faces=np.concatenate(a['parts']);r=np.linalg.norm(v[:,[0,2]],axis=1);valid=faces[(r[faces]>.8*r.max()).all(1)];points={};rem=[]
for q in v:
 k=tuple(np.round(q,6));rem.append(points.setdefault(k,len(points)))
parents=list(range(len(points)))
def find(i):
 while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
 return i
for f in valid:
 x,y,z=[find(rem[i])for i in f];parents[y]=x;parents[z]=x
comps={}
for f in valid:
 c=find(rem[f[0]]);comps.setdefault(c,set()).update(f.tolist())
for c,ids in sorted(comps.items(),key=lambda kv:-len(kv[1]))[:8]:
 vv=v[list(ids)];rr=np.linalg.norm(vv[:,[0,2]],axis=1);print('COMP',len(ids),'r',rr.min(),rr.max(),'y',vv[:,1].min(),vv[:,1].max(),'angles',len(np.unique(np.round(np.arctan2(vv[:,2],vv[:,0]),3))))
