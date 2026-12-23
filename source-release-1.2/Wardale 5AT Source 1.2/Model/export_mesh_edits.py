"""Run in Blender's Text Editor after selecting the mesh objects to update.

Writes mesh data for Unity's Wardale 5AT > Import Blender mesh edits menu.
Transforms, controls and configuration are edited in Unity, not by this script.
"""
import bpy,struct,json,datetime
from pathlib import Path
from mathutils import Vector

def export_selected(out=None):
    selected=[o for o in bpy.context.selected_objects if o.type=='MESH']
    if not selected:raise RuntimeError('Select the mesh objects to export first')
    if out is None:out=Path(bpy.data.filepath).parent/('Mesh edits '+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    out=Path(out);out.mkdir(parents=True,exist_ok=False);rows=[];seen=set()
    for ob in selected:
        mesh=ob.data;guid=mesh.get('unity_mesh_guid')
        if not guid or guid.startswith('builtin_'):raise RuntimeError('Use normal FBX import for new or built-in primitive objects: '+ob.name)
        if guid in seen:continue
        seen.add(guid);mesh.calc_loop_triangles();dims=json.loads(mesh.get('unity_uv_dimensions','{}'))
        channels=sorted((int(k),int(v)) for k,v in dims.items());records=[];lookup={};subs=[[] for _ in range(int(mesh.get('unity_submesh_count',1)))];corner_normals=mesh.corner_normals
        for tri in mesh.loop_triangles:
            indices=[]
            for loop_index in reversed(tri.loops):
                loop=mesh.loops[loop_index];vi=loop.vertex_index;p=mesh.vertices[vi].co;n=corner_normals[loop_index].vector;uvs=[]
                for channel,dimension in channels:
                    layer=mesh.uv_layers.get('UV'+str(channel));uv=layer.data[loop_index].uv if layer else (0,0)
                    attr=mesh.attributes.get('unity_uv'+str(channel)+'_zw');zw=attr.data[vi].vector if attr else (0,0,0)
                    uvs.append((float(uv[0]),float(uv[1]),float(zw[0]),float(zw[1])))
                record=(float(p.x),float(p.z),float(p.y),float(n.x),float(n.z),float(n.y),*sum(uvs,()))
                if record not in lookup:lookup[record]=len(records);records.append(record)
                indices.append(lookup[record])
            while tri.material_index>=len(subs):subs.append([])
            subs[tri.material_index].extend(indices)
        name=guid+'.bin'
        with (out/name).open('wb') as w:
            def i(v):w.write(struct.pack('<i',v))
            def floats(values):w.write(struct.pack('<'+'f'*len(values),*values))
            i(len(records))
            for r in records:floats(r[:3])
            for r in records:floats(r[3:6])
            i(0) # Unity recalculates tangents after restoring the full UV contract.
            i(len(channels))
            for j,(channel,dimension) in enumerate(channels):
                i(channel);i(dimension)
                for r in records:floats(r[6+4*j:10+4*j])
            i(len(subs))
            for sub in subs:
                i(0);i(len(sub))
                if sub:w.write(struct.pack('<'+'i'*len(sub),*sub))
        rows.append(dict(guid=guid,file=name))
    (out/'mesh-edits.json').write_text(json.dumps(dict(meshes=rows),indent=2),encoding='utf-8')
    print('Exported',len(rows),'mesh assets to',out/'mesh-edits.json')
    return out

if __name__=='__main__':export_selected()
