from pathlib import Path
import sys,json,numpy as np
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools/polish129'))
from author_core import Stage,Geometry

def slab(g,poly,a,b):
 # Polygon in longitudinal/height plane, extruded along transverse X.
 p=np.asarray(poly,float)
 # Ear clipping handles the shaped concave sideframe outline.
 area=np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1));ids=list(range(len(p)))
 if area<0:ids.reverse()
 def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
 faces=[]
 while len(ids)>3:
  found=False
  for j in range(len(ids)):
   ia,ib,ic=ids[j-1],ids[j],ids[(j+1)%len(ids)];A,B,C=p[[ia,ib,ic]]
   if cross(A,B,C)<=1e-12:continue
   if any(cross(A,B,p[k])>=-1e-12 and cross(B,C,p[k])>=-1e-12 and cross(C,A,p[k])>=-1e-12 for k in ids if k not in (ia,ib,ic)):continue
   faces.append([ia,ib,ic]);ids.pop(j);found=True;break
  assert found,poly
 faces.append(ids)
 for side,n in [(a,[-1,0,0]),(b,[1,0,0])]:
  for f in faces:g.face([[side,*p[k]] for k in f],n)
 for q,r in zip(p,np.roll(p,-1,axis=0)):
  n=np.array([0,r[1]-q[1],q[0]-r[0]])*np.sign(area);g.face([[a,*q],[b,*q],[b,*r],[a,*r]],n)

def sideframe(g,s,lod):
 lo=.925;hi=.995;xs=sorted((s*lo,s*hi));bot=lambda t:np.interp(t,[-1.45,-1.15,-.7,-.45,.45,.7,1.15,1.45],[.88,.86,.86,.65,.65,.86,.86,.88]);top=lambda t:np.interp(t,[-1.45,-1.35,1.35,1.45],[.96,1,1,.96])
 # Shaped lightening apertures in the deep centre web, not in spring/axle seats.
 def lower(t,c):
  d=abs(t-c);r=.022;u=max(0,d-(.13-r));return .8+r-np.sqrt(max(0,r*r-u*u))
 def upper(t,c):return 1.725-lower(t,c)
 cuts=[-1.45,-1.35,-1.15,-.7,-.45,.45,.7,1.15,1.35,1.45]
 for c in [-.25,.25]:
  cuts+=list(c+np.array([-.13,-.124,-.113,-.108,.108,.113,.124,.13]))
 cuts=sorted(set(cuts))
 for a,b in zip(cuts,cuts[1:]):
  mid=(a+b)/2;c=next((c for c in [-.25,.25] if abs(mid-c)<.13),None)
  bands=[[(a,bot(a)),(b,bot(b)),(b,top(b)),(a,top(a))]] if c is None else [[(a,bot(a)),(b,bot(b)),(b,lower(b,c)),(a,lower(a,c))],[(a,upper(a,c)),(b,upper(b,c)),(b,top(b)),(a,top(a))]]
  for band in bands:
   for x,n in [(xs[0],[-1,0,0]),(xs[1],[1,0,0])]:g.face([[x,t,h] for t,h in band],n)
  if c is not None:
   for fn,sign in [(lower,1),(upper,-1)]:
    A=np.array([a,fn(a,c)]);B=np.array([b,fn(b,c)]);n=[0,-(B[1]-A[1])*sign,(b-a)*sign];g.face([[xs[0],*A],[xs[1],*A],[xs[1],*B],[xs[0],*B]],n)
 # Outer thin edge faces and the aperture end walls.
 outline=[(-1.45,.88),(-1.45,.96),(-1.35,1),(1.35,1),(1.45,.96),(1.45,.88),(1.15,.86),(.7,.86),(.45,.65),(-.45,.65),(-.7,.86),(-1.15,.86)]
 for a,b in zip(outline,outline[1:]+outline[:1]):
  n=[0,b[1]-a[1],a[0]-b[0]];g.face([[xs[0],*a],[xs[1],*a],[xs[1],*b],[xs[0],*b]],n)
 for c in [-.25,.25]:
  for a in [c-.13,c+.13]:g.face([[xs[0],a,lower(a,c)],[xs[1],a,lower(a,c)],[xs[1],a,upper(a,c)],[xs[0],a,upper(a,c)]],[0,1 if a<c else -1,0])
 # Manufacture the flange as a separate strip following the existing silhouette.
 for curve in [bot,top]:
  nodes=[-1.45,-1.35,-1.15,-.7,-.45,.45,.7,1.15,1.35,1.45]
  points=[(t,curve(t)) for t in nodes]+[(t,curve(t)+(.014 if curve==top else -.014)) for t in reversed(nodes)]
  slab(g,points,*sorted((s*.905,s*1.015)))
 for t in [-.55,0,.55]:
  g.box((*[min(s*.995,s*1.012),t-.012,bot(t)+.025],),(*[max(s*.995,s*1.012),t+.012,top(t)-.025],))
 if lod<2:
  for t in [-1.25,-.65,0,.65,1.25]:g.bolt((s*1.015,t,top(t)-.045),(s,0,0),.011,.006)

def frame_mask(v,f):
 # Select complete disconnected original plates, including their short edges.
 # Broad bounding-box triangle selectors leave caps at decimated LODs.
 _,inv=np.unique(np.round(v,5),axis=0,return_inverse=True);ff=inv[f];parent=list(range(int(inv.max()+1)))
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 for a,b,c in ff:
  a,b,c=find(a),find(b),find(c);parent[b]=a;parent[c]=a
 labels=np.array([find(int(a)) for a in ff[:,0]]);selected=np.zeros(len(f),bool);found=0
 for label in np.unique(labels):
  mask=labels==label;vv=v[np.unique(f[mask])];lo=vv.min(0);hi=vv.max(0)
  if (hi[1]-lo[1]>2.85 and hi[1]-lo[1]<2.95 and abs(lo[2]-.65)<.015 and abs(hi[2]-1)<.06 and hi[0]-lo[0]<.09 and min(abs(lo[0]),abs(hi[0]))>.91):
   selected|=mask;found+=1
 if found!=2:
  print('FRAME COMPONENT DIAGNOSTIC',[(v[np.unique(f[labels==k])].min(0).tolist(),v[np.unique(f[labels==k])].max(0).tolist()) for k in np.unique(labels) if np.ptp(v[np.unique(f[labels==k])],axis=0)[1]>2.8],flush=True)
 assert found==2,('whole original sideframe components',found)
 return selected

def append(stage,row,g,*args,**kwargs):
 n=np.asarray(g.n,float);length=np.linalg.norm(n,axis=1);assert (length>1e-12).all();g.n=(n/length[:,None]).tolist();stage.append(row,g,*args,**kwargs)

def apply(stage):
 rows=json.loads((R/'reference/cp132_tender/current-structure.json').read_text())
 for row in rows:
  if '/tender_bogie_' not in row['path'] or row['material_names']!=['5AT_underframe_matte']:continue
  lod=2 if '/Visual LOD2' in row['path'] else 1 if '/Visual LOD1' in row['path'] else 0
  obj,h,a,parts=stage.decode(row['mesh_id']);v=a[0];f=parts[0]
  mask=frame_mask(v,f)
  assert mask.sum()>20,(row['path'],mask.sum())
  g=Geometry()
  for s in [-1,1]:sideframe(g,s,lod)
  append(stage,row,g,'132 flanged bogie sideframes and relieved centre webs',remove=mask,local=True,uv_transfer=True)
  # Replace the full-width plain rectangular centre bolster, preserving its envelope.
  obj,h,a,parts=stage.decode(row['mesh_id']);v=a[0];f=parts[0]
  box=(abs(v[:,0])<=.9251)&(abs(v[:,1])<=.2301)&(v[:,2]>=.6599)&(v[:,2]<=.8201)
  corner=(abs(abs(v[:,0])-.925)<.009)&(abs(abs(v[:,1])-.23)<.009)&((abs(v[:,2]-.66)<.009)|(abs(v[:,2]-.82)<.009));mask=np.all(corner[f],axis=1)
  # Only the large original box faces; slender nearby brake members are outside height.
  if lod==2 and mask.sum()<8:continue
  assert mask.sum()>=8,(row['path'],'bolster',mask.sum())
  g=Geometry();g.box((-.925,-.23,.804),(.925,.23,.82))
  web=Geometry();slab(web,[(-.925,.736),(-.4,.676),(.4,.676),(.925,.736),(.925,.804),(-.925,.804)],-.014,.014)
  vv,nn,ff,uv=web.arrays();vv=vv[:,[1,0,2]];nn=nn[:,[1,0,2]];base=len(g.v);g.v.extend(vv);g.n.extend(nn);g.uv.extend(uv);g.f.extend(ff[:,[0,2,1]]+base)
  for s in [-1,1]:
   g.box((s*.925-.015,-.23,.736),(s*.925+.015,.23,.804))
   for x in [.25,.62]:
    g.box((s*x-.009,-.22,.704),(s*x+.009,.22,.804))
  g.box((-.4,-.23,.66),(.4,.23,.676))
  append(stage,row,g,'132 open web centre bolster',remove=mask,local=True,uv_transfer=True)
  g=Geometry();g.lathe((0,0,.985),(0,0,1),[(0,.235),(.007,.25),(.018,.25),(.025,.235)],24 if lod<2 else 12)
  if lod<2:
   for a in np.arange(8)*np.pi/4:g.bolt((.225*np.cos(a),.225*np.sin(a),1.011),(0,0,1),.010,.006)
  append(stage,row,g,'132 concentric rotating bearing flange',local=True,sample=(0,0,.995))
 return stage

if __name__=='__main__':
 stage=Stage(R/'build_out/release110_and_artwork100/Wardale 5AT');apply(stage)
 print(json.dumps(stage.edits,indent=2),flush=True)
 stage.export('tender132_bogie_pilot')
