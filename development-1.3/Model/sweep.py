"""Turns the running gear through whole revolutions in every gear position and reports parts that pass through each other.
blender -b -P sweep.py -- EXCHANGE motion.tsv [new parts folder]      joints that are meant to touch are listed in JOINTS."""
import sys, os, json, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exchange import *; from mathutils import Vector, Matrix; from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; m = Model(A[0]); new = {}
if len(A) > 2:
    for e in json.load(open(A[2] + '/parts.json'))['meshes']: new[e['guid']] = read(f"{A[2]}/{e['file']}")
side = 'L'; pose = {}
for l in open(A[1]): q = l.rstrip().split('\t'); pose.setdefault((q[0], int(q[1])), {})[q[2]] = np.array(q[3:], float).reshape(3, 4)
JOINTS = {frozenset(p) for p in [('connecting_rod', 'crosshead_piston'), ('connecting_rod', 'wheelset_driving'), ('coupling_rod_front', 'coupling_rod_rear'), ('coupling_rod_front', 'wheelset_driving'), ('coupling_rod_front', 'wheelset_leading'), ('coupling_rod_rear', 'wheelset_driving'), ('coupling_rod_rear', 'wheelset_trailing'), ('eccentric_rod', 'wheelset_driving'), ('eccentric_rod', 'expansion_link'), ('expansion_link', 'radius_rod'), ('radius_rod', 'combination_lever'), ('radius_rod', 'lifting_link'), ('lifting_link', 'reverse_arm'), ('combination_lever', 'union_link'), ('union_link', 'crosshead_piston'), ('combination_lever', 'valve_spindle'), ('reverse_arm', 'reach_rod')]}
def geo(i): return new.get(m.nodes[i]['mesh']) or m.mesh(i)
def bvh(v, t): return BVHTree.FromPolygons([Vector(q) for q in v], [tuple(map(int, x)) for x in t])
first = pose['wheel_fwd100', 0]; moving, fixed = {}, {}
for i, p in enumerate(m.path):                              # the axleboxes themselves are left out: the axles belong in them
    n = m.nodes[i]
    if not n['mesh'] or n['mesh'].startswith('builtin') or n['lod'] or not n['render'] or not p.startswith('PROTO5AT_template/') or 'exploded' in p or 'interior' in p: continue
    owner = next((k for k in p.split('/') if k in first), None); g = geo(i)
    if owner and (owner.endswith('_' + side) or 'wheelset' in owner or owner == 'reach_rod'):
        if 'Oil' in p: continue
        M = m.world[i]; v = g.v @ M[:3, :3].T + M[:3, 3]; own = np.linalg.inv(m.world[[k for k, x in enumerate(m.path) if x.split('/')[-1] == owner and p.startswith(x)][0]]); v = v @ own[:3, :3].T + own[:3, 3]; t = g.tris; moving.setdefault(owner, []).append((v, t))
    elif not owner:
        v = g.v @ m.world[i][:3, :3].T + m.world[i][:3, 3]; t = g.tris; c = v[t]; k = ~((c[:, :, 0].min(1) > -.73) & (abs(c[:, :, 1] - .94).max(1) < .26) & (np.min([abs(c[:, :, 2] - z).max(1) for z in (2.134, 0, -2.578)], 0) < .2)) & (c[:, :, 0].min(1) < -.6) & (c[:, :, 1].min(1) < 2.4) & (c[:, :, 1].max(1) > .1) & (c[:, :, 2].max(1) > -3.7) & (c[:, :, 2].min(1) < 5.6)
        if k.any(): fixed[p.split('/')[-1] if 'native' not in n['name'] else p.split('/')[-2]] = bvh(v, t[k])
if len(A) > 2:
    for e in json.load(open(A[2] + '/parts.json')).get('fresh', []):
        if e['lod'] == 0: g = read(f"{A[2]}/{e['file']}"); fixed['new ' + e['name']] = bvh(g.v, g.tris)
S = {k: (np.concatenate([v for v, _ in L]), np.concatenate([t + sum(len(L[j][0]) for j in range(i)) for i, (_, t) in enumerate(L)])) for k, L in moving.items()}
base = lambda k: k.replace('_L', '').replace('_R', ''); hits = {}
for (clip, step), now in sorted(pose.items()):
    if clip not in ('wheel_rev100', 'wheel_mid', 'wheel_fwd50', 'wheel_fwd100') or step % 2: continue
    T = {}; V = {}
    for k, (v, t) in S.items(): V[k] = v @ now[k][:, :3].T + now[k][:, 3]; T[k] = bvh(V[k], t)
    names = list(T)
    for a in range(len(names)):
        others = [(q, T[q], V[q]) for q in names[a + 1:] if frozenset((base(names[a]), base(q))) not in JOINTS] + [(q, f, None) for q, f in fixed.items()]
        for q, f, _ in others:
            o = T[names[a]].overlap(f)
            if o: c = V[names[a]][S[names[a]][1][[x for x, _ in o]]]; h = hits.setdefault((names[a], q), [0, 0, None]); h[0] += 1; h[2] = (c.reshape(-1, 3).min(0) if h[2] is None else np.minimum(h[2][:3], c.reshape(-1, 3).min(0)), c.reshape(-1, 3).max(0)) if h[2] is None else (np.minimum(h[2][0], c.reshape(-1, 3).min(0)), np.maximum(h[2][1], c.reshape(-1, 3).max(0)))
print('W13 parts', len(S), 'fixed', len(fixed), 'positions 96')
for (a, b), h in sorted(hits.items(), key=lambda x: -x[1][0]): print(f'W13 {a} through {b}: {h[0]} of 96, x {h[2][0][0]:.3f}..{h[2][1][0]:.3f} y {h[2][0][1]:.2f}..{h[2][1][1]:.2f} z {h[2][0][2]:.2f}..{h[2][1][2]:.2f}')
