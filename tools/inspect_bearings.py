from pathlib import Path
import json,collections,math
R=Path(__file__).resolve().parents[1]
d=json.loads((R/'renders/cp53_bearings_baseline/geometry.json').read_text())
for m in d['meshes']:
 v=[tuple(p[k] for k in 'xyz') for p in m['vertices']];planes=collections.Counter()
 for i in range(0,len(m['triangles']),3):
  ids=m['triangles'][i:i+3];xs=[v[j][0] for j in ids]
  if max(xs)-min(xs)<0.000001:planes[round(abs(xs[0]),6)]+=1
 if m['part']!='boiler': print(m['part'],m['pivot'],'x range',round(min(abs(p[0]) for p in v),5),round(max(abs(p[0]) for p in v),5),'planes',planes)
 else:
  ts=[]
  for i in range(0,len(m['triangles']),3):
   ids=m['triangles'][i:i+3];ps=[v[j] for j in ids]
   if all(p[2]>6.45 for p in ps) and max(p[2] for p in ps)-min(p[2] for p in ps)<.00001: ts+=ids
  ns=[m['normals'][i] for i in ts];angles=[math.degrees(math.acos(min(1,abs(n['z'])))) for n in ns]
  print('nose flat faces',len(ts)//3,'normal-angle-range',min(angles) if angles else None,max(angles) if angles else None,'planes',sorted(set(round(v[i][2],6) for i in ts)))
