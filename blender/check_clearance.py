"""Clearance check: mesh-overlap test between parts that are not jointed,
over one revolution.  blender -b <file.blend> -P check_clearance.py -- [steps]"""
import bpy
import bmesh
import sys
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
STEPS = int(argv[0]) if argv else 36
scene = bpy.context.scene

# pairs that are pinned together (or slide in each other) - overlap expected
JOINT = [
    ('connecting_rod', 'crosshead_piston'), ('connecting_rod', 'wheelset_driving'),
    ('coupling_rod_front', 'wheelset_leading'), ('coupling_rod_front', 'wheelset_driving'),
    ('coupling_rod_rear', 'wheelset_trailing'), ('coupling_rod_rear', 'wheelset_driving'),
    ('coupling_rod_front', 'coupling_rod_rear'),
    ('eccentric_rod', 'wheelset_driving'), ('eccentric_rod', 'expansion_link'),
    ('expansion_link', 'radius_rod'), ('radius_rod', 'combination_lever'),
    ('radius_rod', 'lifting_link'), ('lifting_link', 'reverse_arm'),
    ('combination_lever', 'union_link'), ('combination_lever', 'valve_spindle'),
    ('union_link', 'crosshead_piston'),
    ('expansion_link', 'chassis'), ('crosshead_piston', 'chassis'),
    ('valve_spindle', 'chassis'), ('reverse_arm', 'chassis'),
    ('wheelset', 'chassis'),          # axleboxes / brake blocks sit on the wheels
    ('bogie_wheelset', 'chassis'),
    ('bogie_wheelset', 'leading_bogie'), # native bogie axleboxes/brake blocks
    ('reach_rod', 'reverse_arm'), ('reach_rod', 'cab'),      # nut in the screw housing; passes the cab front in a slot
    ('reverse_arm', 'fairing'),                              # reach-rod arm rises through a running-board slot
    ('ctl_reverser', 'cab_fittings'),                        # handwheel hub on its screw spindle
]


def base(name):
    for suf in ('_R', '_L'):
        if name.endswith(suf):
            return name[:-2], suf
    return name, ''


def jointed(a, b):
    (na, sa), (nb, sb) = base(a), base(b)
    for x, y in JOINT:
        for p, q in ((na, nb), (nb, na)):
            if p.startswith(x) and q.startswith(y):
                return True
    return False


obs = [o for o in scene.objects if o.type == 'MESH' and o.users_collection[0].name != 'ground']
moving = {o.name for o in obs if o.animation_data and o.animation_data.action}
hits = {}
dg = bpy.context.evaluated_depsgraph_get()
CLIP_STARTS = [int(x) for x in argv[1].split(',')] if len(argv) > 1 else [scene.frame_start]
FRAMES = [f0 + round(k * (scene.frame_end + 1 - scene.frame_start) / STEPS) for f0 in CLIP_STARTS for k in range(STEPS)]
for fr in FRAMES:
    scene.frame_set(fr)
    dg = bpy.context.evaluated_depsgraph_get()
    trees = {}
    for o in obs:
        oe = o.evaluated_get(dg)
        me = oe.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        oe.to_mesh_clear()
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.transform(o.matrix_world)
        verts = [v.co.copy() for v in bm.verts]
        polys = [tuple(x.index for x in f.verts) for f in bm.faces]
        bm.free()
        trees[o.name] = BVHTree.FromPolygons(verts, polys)
    names = sorted(trees)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if a not in moving and b not in moving:
                continue
            if jointed(a, b):
                continue
            ov = trees[a].overlap(trees[b])
            if ov:
                hits.setdefault((a, b), []).append((fr, len(ov)))

if not hits:
    print('CLEARANCE: no unexpected contacts in %d positions' % STEPS)
for (a, b), lst in sorted(hits.items()):
    print('CONTACT %-28s x %-28s frames %s' % (a, b, ' '.join('%d(%d)' % x for x in lst[:12])))
