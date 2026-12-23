"""Build two derived mesh levels without modifying the full-detail authoring file.
Usage: blender -b textured_current/5AT_running_gear.blend -P lod.py -- <derived directory>
Unity attaches render-only mesh copies after building functional components.
"""
import bpy, sys, json, shutil
from pathlib import Path
from mathutils import Matrix
out = Path(sys.argv[sys.argv.index('--') + 1])
out.mkdir(parents=True, exist_ok=True)
source = Path(bpy.data.filepath)
bpy.context.scene.frame_set(1050)
for ob in list(bpy.data.objects):
    if ob.name.endswith(('_LOD1', '_LOD2')):
        bpy.data.objects.remove(ob, do_unlink=True)
coll = bpy.data.collections.get('lod_meshes') or bpy.data.collections.new('lod_meshes')
if coll.name not in bpy.context.scene.collection.children:
    bpy.context.scene.collection.children.link(coll)
def tris(mesh): return sum(len(p.vertices)-2 for p in mesh.polygons)
def excluded(ob):
    return ob.name.startswith(('lamp_', 'window_front_', 'cab_front_window_', 'wiper_', 'proxy_'))
records=[]
for ob in list(bpy.data.objects):
    if ob.type != 'MESH' or any(c.name in ('ground','proxies','lod_meshes','lod1') for c in ob.users_collection):
        continue
    if excluded(ob): continue
    n=tris(ob.data); size=max(ob.dimensions)
    shell=ob.name in ('boiler','fairing_valance','tender_body','cab_shell','front_lamps')
    closure=any(x in ob.name for x in ('door','window','hatch','lid'))
    wheel='wheel' in ob.name
    row=dict(name=ob.name, original=n, levels=[])
    for level in (1,2):
        cull=ob.name in ('cab_instrument_art','cabinet_door_art') or (not shell and not closure and size < (.20 if level == 1 else .45))
        if cull:
            row['levels'].append(dict(level=level, mesh=None, triangles=0)); continue
        ratio=(.75 if wheel else .38) if level == 1 else (.50 if wheel else .16)
        preserve=closure or n < 180 or ob.name in ('cab_shell','smoke_deflectors','front_lamps','chimney')
        if preserve: mesh=ob.data.copy()
        else:
            modifier=ob.modifiers.new('Derived LOD reduction','DECIMATE')
            if shell:
                # Collapse can drag differently coloured shell regions across
                # each other. Planar reduction respects material and hard edges.
                modifier.decimate_type='DISSOLVE'
                modifier.angle_limit=.01 if level == 1 else .025
                modifier.delimit={'MATERIAL','NORMAL','UV'}
            else:
                modifier.decimate_type='COLLAPSE';modifier.ratio=ratio
                modifier.use_collapse_triangulate=True
            deps=bpy.context.evaluated_depsgraph_get()
            mesh=bpy.data.meshes.new_from_object(ob.evaluated_get(deps))
            ob.modifiers.remove(modifier)
        mesh.name=ob.name+'_LOD'+str(level)
        child=bpy.data.objects.new(mesh.name,mesh);coll.objects.link(child)
        child.parent=ob;child.matrix_parent_inverse=Matrix.Identity(4);child.matrix_basis=Matrix.Identity(4)
        row['levels'].append(dict(level=level,mesh=child.name,triangles=tris(mesh)))
    records.append(row)
report=dict(source=str(source),parts=records,
    triangles=[sum(r['original'] for r in records)]+[sum(r['levels'][i]['triangles'] for r in records) for i in (0,1)],
    note='Eligible authored meshes only, excluding native injected fittings and runtime draw calls.')
(out/'lod_manifest.json').write_text(json.dumps(report,indent=2))
for filename in ('controls.json','tender.json'):shutil.copy2(source.parent/filename,out/filename)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'5AT_running_gear.blend'))
print('LOD_TRIANGLES',report['triangles'],'PARTS',len(records))
