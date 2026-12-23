"""Read locked UVs and geometry; never save or change the authoring .blend."""
import bpy, json, sys, hashlib
import numpy as np
from pathlib import Path
from collections import defaultdict

ROOT = Path(sys.argv[sys.argv.index('--') + 1])
OUT = ROOT / 'renders/cab_materials_v1'
OUT.mkdir(parents=True, exist_ok=True)
layout = json.loads((ROOT/'renders/textured_current/paint_layout.json').read_text())
triangles = []
components = []
for atlas in ('cab', 'engine'):
    objects = defaultdict(dict)
    for row in layout[atlas]:
        objects[row['object']][row['polygon']] = row
    for name, rows in objects.items():
        ob = bpy.data.objects.get(name)
        if not ob or ob.type != 'MESH':
            raise RuntimeError('Missing matching object ' + name)
        mesh = ob.data
        mesh.calc_loop_triangles()
        parent = {p: p for p in rows}
        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]; a = parent[a]
            return a
        shared = {}
        for pid, row in rows.items():
            for vid in mesh.polygons[pid].vertices:
                key = (row['material'], vid)
                if key in shared:
                    a, b = find(pid), find(shared[key]); parent[a] = b
                else:
                    shared[key] = pid
        groups = defaultdict(list)
        for pid in rows:
            groups[find(pid)].append(pid)
        component_for = {}
        for pids in groups.values():
            material = rows[pids[0]]['material']
            verts = sorted(set(v for pid in pids for v in mesh.polygons[pid].vertices))
            positions = np.array([list(ob.matrix_world @ mesh.vertices[v].co) for v in verts])
            cid = len(components) + 1
            normals = np.array([list((ob.matrix_world.to_3x3().inverted().transposed() @ mesh.polygons[p].normal).normalized()) for p in pids])
            comp = dict(id=cid, atlas=atlas, object=name, material=material,
                        polygons=len(pids), min=positions.min(0).tolist(), max=positions.max(0).tolist(),
                        normal_mean=normals.mean(0).tolist())
            components.append(comp)
            for pid in pids: component_for[pid] = cid
        for tri in mesh.loop_triangles:
            if tri.polygon_index not in rows: continue
            row = rows[tri.polygon_index]
            poly = mesh.polygons[tri.polygon_index]
            uv_by_loop = dict(zip(poly.loop_indices, row['uv']))
            uv = [uv_by_loop[i] for i in tri.loops]
            actual = [list(mesh.uv_layers['5AT_UV'].data[i].uv) for i in tri.loops]
            if np.max(np.abs(np.array(actual)-np.array(uv))) > 2e-6:
                raise RuntimeError('Mesh/layout UV mismatch: '+name)
            normal = (ob.matrix_world.to_3x3().inverted().transposed() @ poly.normal).normalized()
            # Cab plus the real backhead plate, which is on the engine atlas.
            pos = [list(ob.matrix_world @ mesh.vertices[i].co) for i in tri.vertices]
            p = np.array(pos)
            backhead = atlas == 'engine' and name == 'boiler' and p[:,1].max() < -2.69 and p[:,1].min() > -2.75 and normal.y < -.5
            if atlas != 'cab' and not backhead: continue
            triangles.append(dict(atlas=atlas, object=name, material=row['material'],
                                  component=component_for[tri.polygon_index], polygon=tri.polygon_index,
                                  uv=uv, position=pos, normal=list(normal), backhead=bool(backhead)))

result = dict(source=str(bpy.data.filepath), source_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
              components=components, triangles=triangles)
(OUT/'measured_geometry.json').write_text(json.dumps(result,separators=(',',':')))
cab_components = [c for c in components if c['atlas']=='cab']
(OUT/'surface_inventory.json').write_text(json.dumps(cab_components,indent=2))
for c in cab_components:
    if c['material'] in ('leather','cloth','wood','steel_dark','cab_interior'):
        print(json.dumps(c),flush=True)
print('MEASURED',len(triangles),'triangles; backhead',sum(t['backhead'] for t in triangles),flush=True)
