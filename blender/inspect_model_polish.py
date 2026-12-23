import bpy, json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
bpy.context.scene.frame_set(1)
result={}
for ob in bpy.data.objects:
    if ob.type!='MESH' or '_LOD' in ob.name: continue
    if ob.name not in ['cab_shell','roof_hatch','cab_fittings','cab_static_fittings','fairing_valance','buffer_beams','crosshead_R','connecting_rod_R','wheel_driver_R','cab_rear_door']: continue
    mesh=ob.data; adj=[[] for v in mesh.vertices]
    for e in mesh.edges:
        a,b=e.vertices;adj[a].append(b);adj[b].append(a)
    seen=set();parts=[]
    for i in range(len(adj)):
        if i in seen:continue
        stack=[i];seen.add(i);ids=[]
        while stack:
            v=stack.pop();ids.append(v)
            for n in adj[v]:
                if n not in seen:seen.add(n);stack.append(n)
        pts=[ob.matrix_world@mesh.vertices[v].co for v in ids]
        parts.append({'count':len(ids),'min':[round(min(v[a] for v in pts),6) for a in range(3)],'max':[round(max(v[a] for v in pts),6) for a in range(3)]})
    result[ob.name]=parts
(root/'reference/cp31_model_polish/components.json').write_text(json.dumps(result,indent=2))
print('OBJECTS',','.join(o.name for o in bpy.data.objects if o.type=='MESH' and '_LOD' not in o.name))
