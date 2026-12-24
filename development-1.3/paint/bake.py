"""Lays the model out flat: for every pixel of a paint sheet, where it is on the loco, which way it faces, which part it belongs to, how deep in a corner, how close to an edge, how near something sticking out above it.
blender -b -P bake.py -- EXCHANGE PARTS engine|tender|cab OUT.npz"""
import sys, os, json, math, numpy as np; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../model')
from exchange import *; from mathutils import Vector; from mathutils.bvhtree import BVHTree
EX, PARTS, SHEET, OUT = sys.argv[sys.argv.index('--') + 1:]; m = Model(EX); d = json.load(open(PARTS + '/parts.json')); new = {e['guid']: e['file'] for e in d['meshes']}; N = 2048; got = {}
def geo(i):
    g = m.nodes[i]['mesh']
    if g not in got: got[g] = read(f'{PARTS}/{new[g]}') if g in new else m.mesh(i)
    return got[g]
def place(i, g): R = m.world[i][:3, :3]; return g.v @ R.T + m.world[i][:3, 3], g.n @ np.linalg.inv(R)
want = {'engine': ('PROTO5AT_template', 'PROTO5AT_interactables'), 'cab': ('PROTO5AT_interior', 'PROTO5AT_interactables', 'PROTO5AT_template'), 'tender': ('PROTO5AT_tender_template', 'PROTO5AT_tender_interactables')}[SHEET]
P, Nn, UV, T, ID, names, allv, allt = [], [], [], [], [], [], [], []; k = kk = 0
for i, p in enumerate(m.path):
    n = m.nodes[i]
    if not n['mesh'] or n['mesh'].startswith('builtin') or n['lod'] or not n['render'] or p.split('/')[0] not in want or 'exploded' in p: continue
    g = geo(i); v, nn = place(i, g); allv.append(v); allt.append(g.tris + kk); kk += len(v)
    for j, q in enumerate(n['materials']):
        if not q or f'5AT_{SHEET}_surface' not in q or 0 not in g.uv or j >= len(g.sub) or not len(g.sub[j]): continue
        name = '/'.join(p.split('/')[-2:]) if 'native' in n['name'] else p.split('/')[-1] ; name = name.split('/native')[0]
        if name not in names: names.append(name)
        P.append(v); Nn.append(nn); UV.append(g.uv[0][:, :2]); T.append(g.sub[j] + k); ID.append(np.full(len(g.sub[j]), names.index(name))); k += len(v)
for e in d['fresh']:
    if e['lod'] == 0: g = read(f"{PARTS}/{e['file']}"); allv.append(g.v); allt.append(g.tris + kk); kk += len(g.v)
P, Nn, UV, T, ID = map(np.concatenate, (P, Nn, UV, T, ID)); Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9); bvh = BVHTree.FromPolygons([Vector(q) for q in np.concatenate(allv)], [tuple(map(int, t)) for t in np.concatenate(allt)])
q = P[T]; area = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1); order = np.argsort(area); own = np.full((N, N), -1, np.int32); B = np.zeros((N, N, 2), np.float32); uv = UV * [N, -N] + [-.5, N - .5]
for t in order:                                                                  # the biggest sheet wins where several pieces share a patch
    a, b, c = uv[T[t]]; x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)) - 1, 0).astype(int); x1, y1 = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)) + 1, N - 1).astype(int); D = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
    if abs(D) < 1e-6 or x1 < x0 or y1 < y0: continue
    x, y = np.meshgrid(np.arange(x0, x1 + 1) - a[0], np.arange(y0, y1 + 1) - a[1]); s = (x * (c[1] - a[1]) - y * (c[0] - a[0])) / D; r = (y * (b[0] - a[0]) - x * (b[1] - a[1])) / D; e = .6 / max(math.sqrt(abs(D)), 1.2); ok = (s > -e) & (r > -e) & (s + r < 1 + e)
    if ok.any(): own[y0:y1 + 1, x0:x1 + 1][ok] = t; B[y0:y1 + 1, x0:x1 + 1][ok] = np.stack([s[ok], r[ok]], 1)
on = own >= 0; t = T[own[on]]; b = np.clip(B[on], 0, 1); w = np.c_[1 - b.sum(1), b]; pos = np.zeros((N, N, 3), np.float32); nrm = pos.copy(); pos[on] = (P[t] * w[..., None]).sum(1); nn = (Nn[t] * w[..., None]).sum(1); nrm[on] = nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9); part = np.full((N, N), -1, np.int16); part[on] = ID[own[on]]
# corners, edges and what hangs above, on every second pixel
rng = np.random.default_rng(3); g = np.pi * (3 - 5 ** .5); K = 16; ray = [np.array([math.cos(i * g) * math.sqrt((i + .5) / K), math.sin(i * g) * math.sqrt((i + .5) / K), math.sqrt(1 - (i + .5) / K)]) for i in range(K)]
half = np.zeros((N // 2, N // 2, 3), np.float32); half[..., 0] = 1; half[..., 2] = 9
for y in range(0, N, 2):
    for x in np.nonzero(on[y, ::2])[0]:
        p, n = pos[y, x * 2].astype(float), nrm[y, x * 2].astype(float); u = np.cross(n, (0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); v = np.cross(n, u); o = Vector(p + n * .004); a = 0
        for r in ray[:: 2 if SHEET == 'x' else 1]:
            h = bvh.ray_cast(o, Vector(u * r[0] + v * r[1] + n * r[2]), .45)[3]; a += 1 if h is None else h / .45
        e = 0; o = Vector(p - n * .003)
        for q in range(6): c = math.cos(q * 1.0472 + .3); s = math.sin(q * 1.0472 + .3); e += bvh.ray_cast(o, Vector((u * c + v * s) * .97 - n * .24), .016)[3] is not None
        h = bvh.ray_cast(Vector(p + n * .008), Vector((0, 1, 0)), .9)[3] if n[1] > -.3 else 0; half[y // 2, x] = a / K, e / 6, 9 if h is None else h
np.savez_compressed(OUT, pos=pos, nrm=nrm.astype(np.float16), part=part, half=half.astype(np.float16), names=np.array(names)); print('W13 laid out', SHEET, on.mean(), len(names))
