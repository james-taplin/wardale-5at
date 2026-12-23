from pathlib import Path
import json,math,collections
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'reference/cp51_before_tender_sides'
d=json.loads((out/'sol_evidence/tender_native_tangent_mesh.json').read_text());v=[tuple(p[a] for a in 'xyz') for p in d['positions']];ns=[tuple(p[a] for a in 'xyz') for p in d['normals']]
flat=set();strips=collections.Counter();faces=d['triangles']
for k in range(0,len(faces),3):
 ids=faces[k:k+3];p=[v[i] for i in ids]
 for y in (2.038,2.223,2.532):
  if all(1.2988<=abs(q[0])<=1.3062 and abs(q[1]-y)<.0082 for q in p):strips[y]+=1
 if all(abs(abs(q[0])-1.3)<.00002 for q in p) and all(q[0]*p[0][0]>0 for q in p):
  a=tuple(p[1][i]-p[0][i] for i in range(3));b=tuple(p[2][i]-p[0][i] for i in range(3));cross=(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]);mag=math.sqrt(sum(x*x for x in cross))
  if mag>1e-9 and abs(cross[0])/mag>.99999:flat.update(ids)
errors=[math.degrees(math.acos(min(1,max(-1,abs(ns[i][0]))))) for i in flat]
rows=dict(stripTriangles=dict(strips),flatSideVertices=len(flat),nonPlanarShadingVertices=sum(e>.01 for e in errors),maxSideNormalDeviationDegrees=max(errors),examples=[dict(position=v[i],normal=ns[i]) for i in flat if abs(ns[i][0])<.999][:10])
(out/'side_mesh_diagnosis.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
