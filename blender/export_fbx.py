"""Export the engine and tender as FBX for Unity/CCL.
  blender -b <5AT_running_gear.blend> -P export_fbx.py -- <outdir>
Writes <outdir>/5AT_loco.fbx (meshes + empties + one baked take, frames 0..1100: the wheel clips and the
reverser clip; Unity splits it by frame range), <outdir>/5AT_tender.fbx (tender-local coordinates, no animation)
and <outdir>/export_check.json (reference world poses in Unity axes, to verify the import).
Axes: Blender (X right, Y forward, Z up) -> Unity (X right, Y up, Z forward); 1 unit = 1 m.
Meshes are triangulated here (Unity can mis-triangulate concave n-gons)."""
import bpy
import bmesh
import json
import os
import sys

OUT = sys.argv[sys.argv.index('--') + 1]
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene

# Derived LOD children export as mesh assets; Unity strips the temporary hierarchy.
for ob in list(bpy.data.objects):
    cn = ob.users_collection[0].name if ob.users_collection else ''
    if ob.type in ('CAMERA', 'LIGHT') or cn == 'ground':
        bpy.data.objects.remove(ob)

# triangulate every mesh (shared meshes once)
done = set()
for ob in bpy.data.objects:
    if ob.type != 'MESH' or ob.data.name in done:
        continue
    done.add(ob.data.name)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.to_mesh(ob.data)
    bm.free()


def in_tender(ob):
    while ob.parent:
        ob = ob.parent
    return any(c.name == 'tender' for c in ob.users_collection)


def u3(v):
    """Blender vector -> Unity (x, y, z)"""
    return [round(v.x, 5), round(v.z, 5), round(v.y, 5)]


# reference poses (world, Unity axes) for the import check
CHECK = {'frames': {}, 'fps': sc.render.fps}
probe = [o for o in ('wheelset_driving', 'coupling_rod_front_R', 'connecting_rod_R', 'crosshead_piston_R', 'expansion_link_R',
                     'radius_rod_R', 'combination_lever_L', 'union_link_L', 'ctl_reverser', 'reach_rod', 'wiper_R', 'ctl_regulator', 'ctl_handbrake',
                     'cab_door_R', 'boiler') if o in bpy.data.objects]
dg = bpy.context.evaluated_depsgraph_get()


def aabb(name):
    ob = bpy.data.objects[name]
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    pts = [ob.matrix_world @ v.co for v in me.vertices]
    ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    sz = [hi[i] - lo[i] for i in range(3)]
    return [round(c[0], 5), round(c[2], 5), round(c[1], 5)], [round(sz[0], 5), round(sz[2], 5), round(sz[1], 5)]


for fr in (0, 18, 236, 400, 818, 1000, 1050, 1100):
    sc.frame_set(fr)
    CHECK['frames'][fr] = {}
    for n in probe:
        c, sz = aabb(n)
        CHECK['frames'][fr][n] = dict(pos=c, fwd=sz, up=[0, 0, 0])
sc.frame_set(0)

common = dict(use_selection=True, object_types={'MESH', 'EMPTY'}, apply_scale_options='FBX_SCALE_ALL',
              axis_forward='-Z', axis_up='Y', bake_space_transform=False, mesh_smooth_type='FACE',
              use_mesh_modifiers=False, add_leaf_bones=False, path_mode='STRIP')

# ---- engine
bpy.ops.object.select_all(action='DESELECT')
loco = [o for o in bpy.data.objects if not in_tender(o)]
for o in loco:
    o.select_set(True)
sc.frame_start, sc.frame_end = 0, 1100
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, '5AT_loco.fbx'), bake_anim=True, bake_anim_use_all_bones=False,
                         bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False,
                         bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.0, **common)

# ---- tender: move to tender-local coordinates (origin midway between the bogie pivots)
tj = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'tender.json')))
ox, oy, oz = [v / 1000 for v in tj['info']['car_origin_mm']]
bpy.ops.object.select_all(action='DESELECT')
tend = [o for o in bpy.data.objects if in_tender(o)]
for o in tend:
    if o.parent is None:
        o.location.x -= ox
        o.location.y -= oy
        o.location.z -= oz
    o.select_set(True)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, '5AT_tender.fbx'), bake_anim=False, **common)

CHECK['loco_objects'] = len(loco)
CHECK['tender_objects'] = len(tend)
CHECK['tender_origin_engine_frame_m'] = [ox, oz, oy]
with open(os.path.join(OUT, 'export_check.json'), 'w') as fh:
    json.dump(CHECK, fh, indent=1)
with open(os.path.join(OUT, 'export_check.csv'), 'w') as fh:           # flat copy for the Unity import check
    for fr, objs in CHECK['frames'].items():
        for n, d in objs.items():
            fh.write(','.join([str(fr), n] + [str(x) for x in d['pos'] + d['fwd'] + d['up']]) + '\n')
print('EXPORTED loco %d objects, tender %d objects -> %s' % (len(loco), len(tend), OUT))
