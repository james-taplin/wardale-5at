import bpy,sys,json
from mathutils import Vector
from pathlib import Path
rows=[]
for ob in bpy.data.objects:
 if ob.type!='MESH' or not ob.name.startswith('tender'):continue
 mesh=ob.data;adj=[[] for v in mesh.vertices]
 for e in mesh.edges:
  a,b=e.vertices;adj[a].append(b);adj[b].append(a)
 unseen=set(range(len(adj)))
 while unseen:
  seed=unseen.pop();todo=[seed];part=[seed]
  while todo:
   for j in adj[todo.pop()]:
    if j in unseen:unseen.remove(j);todo.append(j);part.append(j)
  ps=[ob.matrix_world@mesh.vertices[i].co for i in part]
  lo=Vector(tuple(min(p[j] for p in ps) for j in range(3)));hi=Vector(tuple(max(p[j] for p in ps) for j in range(3)));c=(lo+hi)/2
  if abs(c.x)<.43 and -6.2<c.y<-5.15 and 1.3<c.z<1.95 and len(part)<250:
   rows.append(dict(object=ob.name,verts=len(part),lo=list(lo),hi=list(hi)))
Path(sys.argv[-1]).write_text(json.dumps(rows,indent=2))
