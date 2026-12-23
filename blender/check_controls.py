"""Sweep every cab control through its travel and test for contact with the cab,
backhead, fittings, needles and other controls (at rest). Contact within
R_PIVOT of the control's own pivot is ignored (spindle / valve body seat).
  blender -b <file.blend> -P check_controls.py -- <controls.json> [steps]"""
import bpy
import sys
import json
import bmesh
from math import radians
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:]
CTL = json.load(open(argv[0]))['controls']
STEPS = int(argv[1]) if len(argv) > 1 else 10
R_PIVOT = 0.075
STATIC = json.load(open(argv[0])).get('static', []) + ['cab_shell', 'boiler', 'cab_fittings', 'cab_fittings_extra', 'fairing_valance', 'front_lamps', 'boiler_fittings', 'chassis_L', 'chassis_R', 'cab_rear_fittings', 'cab_electrical_cabinet', 'cab_dummy_valves', 'electrical_equipment', 'battery_box', 'cab_handbrake_pillar', 'roof_hatch_hinges']
sys.path.insert(0, bpy.path.abspath('//'))


def tree(o):
    dg = bpy.context.evaluated_depsgraph_get()
    oe = o.evaluated_get(dg)
    me = oe.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    oe.to_mesh_clear()
    bmesh.ops.triangulate(bm, faces=bm.faces[:])          # proper triangulation of concave n-gons
    bm.transform(o.matrix_world)
    v = [x.co.copy() for x in bm.verts]
    p = [tuple(x.index for x in f.verts) for f in bm.faces]
    c = [sum((v[i] for i in q), Vector()) / len(q) for q in p]
    bm.free()
    return BVHTree.FromPolygons(v, p), c


def pose(ob, c, t):
    a, b = c['travel']
    v = a + (b - a) * t
    r = ob['_rest']
    R0 = Matrix([r[0:4], r[4:8], r[8:12], r[12:16]])
    if c['kind'] in ('slide', 'button', 'window_slide'):
        d = [0.0, 0.0, 0.0]
        d['XYZ'.index(c['axis'])] = v / 1000
        ob.matrix_basis = R0 @ Matrix.Translation(d)
    else:
        ob.matrix_basis = R0 @ Matrix.Rotation(radians(v), 4, c['axis'])


bpy.context.scene.frame_set(1050)   # reverser clip at mid travel (pointer/wheel at rest)
objs = {c['name']: bpy.data.objects[c['object']] for c in CTL}
for c in CTL:
    ob = objs[c['name']]
    ob['_rest'] = [x for row in ob.matrix_basis for x in row]
others = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name in STATIC or o.name.startswith('needle_')
                                                              or o.name.startswith('water_column'))]
static_trees = {o.name: tree(o) for o in others}
rest_trees = {c['name']: tree(objs[c['name']]) for c in CTL}
bad = 0
for c in CTL:
    ob = objs[c['name']]
    piv = Vector(c['pivot_mm']) / 1000
    hits = {}
    for k in range(STEPS + 1):
        pose(ob, c, k / STEPS)
        bpy.context.view_layer.update()
        t, cen = tree(ob)
        targets = list(static_trees.items()) + [(n, rest_trees[n]) for n in rest_trees if n != c['name']]
        for name, (tt, _) in targets:
            for i, j in t.overlap(tt):
                if (cen[i] - piv).length > R_PIVOT:
                    hits.setdefault(name, set()).add(round(k / STEPS, 2))
    pose(ob, c, 0.0)
    if hits:
        bad += 1
        print('CTL %-18s hits %s' % (c['name'], '; '.join('%s@%s' % (n, sorted(v)) for n, v in hits.items())))
ANI = [a for a in json.load(open(argv[0])).get('animated', []) if 'travel' in a]
for a in ANI:
    ob = bpy.data.objects[a['object']]
    ob['_rest'] = [x for row in ob.matrix_basis for x in row]
    piv = ob.matrix_world.translation.copy()
    ax = (ob.matrix_world.to_3x3() @ Vector([1.0 if c_ == a['axis'] else 0.0 for c_ in 'XYZ'])).normalized()
    rot = a['kind'] not in ('slide', 'button', 'window_slide')

    def dist(c):
        d = c - piv
        return (d - ax * d.dot(ax)).length if rot else d.length
    hits = {}
    own = {a['object']} | {ch.name for ch in ob.children} | ({ob.parent.name} if ob.parent else set())
    for k in range(STEPS + 1):
        pose(ob, a, k / STEPS)
        bpy.context.view_layer.update()
        t, cen = tree(ob)
        targets = list(static_trees.items()) + [(n, rest_trees[n]) for n in rest_trees]
        for name, (tt, _) in targets:
            if name in own:
                continue
            for i, j in t.overlap(tt):
                if dist(cen[i]) > R_PIVOT:
                    hits.setdefault(name, set()).add(round(k / STEPS, 2))
    pose(ob, a, 0.0)
    print('ANIM %-18s %s' % (a['name'], 'clear' if not hits else '; '.join('%s@%s' % (n, sorted(v)) for n, v in hits.items())))
print('CONTROLS: %d of %d controls have contacts' % (bad, len(CTL)))
