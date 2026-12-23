"""Does any new part hide a control, gauge or label, or stand in the way of a moving control?
blender -b -P sight.py -- EXCHANGE PARTS"""
import sys, os, json, math, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exchange import *; from mathutils import Vector; from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; m = Model(A[0]); d = json.load(open(A[1] + '/parts.json')); bvh = lambda v, t: BVHTree.FromPolygons([Vector(q) for q in v], [tuple(map(int, x)) for x in t])
def place(i, g): return g.v @ m.world[i][:3, :3].T + m.world[i][:3, 3]
new = {e['guid']: e['file'] for e in d['meshes']}; walls = []
for e in d['fresh']:
    if e['lod'] == 0 and e['name'].startswith('Cab'): g = read(f"{A[1]}/{e['file']}"); walls.append((e['name'], g.v, g.tris))
for i, p in enumerate(m.path):
    if m.nodes[i]['mesh'] in new and not m.nodes[i]['lod'] and p.startswith('PROTO5AT_template') and ('cab_shell' in p or 'engine/boiler/' in p):
        g = read(f"{A[1]}/{new[m.nodes[i]['mesh']]}"); q = place(i, g); fresh = g.uv[2][:, 2] > 3.5; t = g.tris[fresh[g.tris].all(1)]; t = t[q[t][:, :, 2].min(1) < -2.2]; walls.append((p.split('/')[-2], q, t))
walls = [(n, bvh(v, t), v[t].reshape(-1, 3)) for n, v, t in walls if len(t)]; want = {}
for i, p in enumerate(m.path):
    n = m.nodes[i]
    if not n['mesh'] or n['mesh'].startswith('builtin') or not n['render'] or n['lod'] or not p.startswith(('PROTO5AT_interior', 'PROTO5AT_template', 'PROTO5AT_interactables')): continue
    name = next((q for q in p.split('/') if q.startswith(('ctl_', 'Indicator '))), None) or ('gauges' if 'cab_instrument_art' in p else None) or ('label %.2f %.2f %.2f' % tuple(place(i, m.mesh(i)).mean(0)) if any('label' in q.lower() for q in n['materials']) else None) or next((q for q in p.split('/') if q in ('Sealed fire viewing window', 'Fuel cut warning', 'Fuel flow gauge', 'Ancillary status')), None)
    if name: want.setdefault(name, []).append(place(i, m.mesh(i)))
bad = 0
for name, vs in sorted(want.items()):
    v = np.unique(np.round(np.concatenate(vs), 3), axis=0); v = v[np.random.default_rng(1).permutation(len(v))[:250]]; worst = (0, '')
    for who, eye in (('driver', (-.75, 3.05, -3.75)), ('middle', (0, 3.05, -4.1)), ('fireman', (.75, 3.05, -3.75))):
        e = Vector(eye); hid = {}
        for q in v:
            to = Vector(q) - e; L = to.length
            for n, b, _ in walls:
                if b.ray_cast(e, to.normalized(), L - .004)[3] is not None: hid[n] = hid.get(n, 0) + 1
        if hid: k = max(hid, key=hid.get); worst = max(worst, (hid[k] / len(v), f'{k} from the {who}'))
    limit = .02 if name.startswith('label') or 'auge' in name or 'Indicator' in name else .12
    if worst[0] > limit: bad += 1; print(f'W13 HIDDEN {name}: {worst[0]:.0%} by {worst[1]}')
# moving controls: turned through their whole travel about their own axis
rig = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Rig data', 'controls.json')))['controls']; AX = {'X': (1, 0, 0), 'Y': (0, 0, 1), 'Z': (0, 1, 0)}
for c in rig:
    i = next((i for i, p in enumerate(m.path) if p.split('/')[-1] == c['object'] and p.startswith('PROTO5AT_te')), None)
    if i is None or c['kind'] not in ('lever', 'wheel', 'handwheel', 'pedal', 'button', 'knob', 'switch'): continue
    parts = [(place(j, m.mesh(j)), m.mesh(j).tris) for j, p in enumerate(m.path) if (p + '/').startswith(m.path[i] + '/') and m.nodes[j]['mesh'] and m.nodes[j]['render'] and not m.nodes[j]['lod']]
    if not parts: continue
    piv = m.world[i][:3, 3]; ax = np.array(AX[c['axis']], float); lo, hi = c['travel'] if c['kind'] == 'lever' else (0, 0); touch = set()
    for sign in (1, -1):
        for a in np.radians(np.linspace(lo, hi, 9 if hi > lo else 1)):
            a *= sign; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); R = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
            for v, t in parts:
                b = bvh((v - piv) @ R.T + piv, t)
                for n, w, _ in walls:
                    if b.overlap(w): touch.add((n, 'at rest' if a == 0 else 'turned one way or the other'))
    for n, how in sorted(touch): bad += 1; print(f'W13 TOUCH {c["name"]} and {n}, {how}')
print('W13 sight:', len(want), 'things looked at,', bad, 'to look into')
