from inventory_current import R,mesh,o,t,tr,w,filters
import numpy as np,json


from UnityPy.helpers.MeshHelper import MeshHandler
out=[]
for mid in [6916915796576212502,-3900633039743008174]:
 go=next(g for g,(_,m) in filters.items() if m==mid);data=mesh(mid,w(tr[go]));v=data['vertices'];f=data['triangles']
 _,inv=np.unique(np.round(v,5),axis=0,return_inverse=True);ff=inv[f];edges=np.concatenate([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]]);parent=list(range(int(inv.max()+1)))
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 for a,b in edges:
  a,b=find(a),find(b)
  if a!=b:parent[b]=a
 roots=np.array([find(i) for i in range(len(parent))]);_,labels=np.unique(roots,return_inverse=True);nc=labels.max()+1
 for c in range(nc):
  mask=labels[ff[:,0]]==c;used=np.unique(f[mask]);vv=v[used]
  if not len(vv) or vv[:,1].min()>1.5:continue
  row=dict(mesh=mid,component=c,faces=int(mask.sum()),bounds=[vv.min(0).tolist(),vv.max(0).tolist()]);out.append(row)
  if vv[:,1].min()>.6 or vv[:,1].max()>1.14:print(row)
(R/'reference/cp132_tender/components.json').write_text(json.dumps(out,indent=2))
