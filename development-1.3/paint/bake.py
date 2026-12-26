"""Lays the model out flat: for every pixel of a paint sheet, where it is on the loco, which way it faces, which part it belongs to, how deep in a corner, how close to an edge, how near something sticking out above it.
blender -b -P bake.py -- EXCHANGE PARTS engine|tender|cab OUT.npz [k/n: only the k-th of n bands of the sheet]      (paint/bake.sh runs the lot and joins the bands)"""
import sys, os, json, math, numpy as np; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../model')
from exchange import *; from mathutils import Vector; from mathutils.bvhtree import BVHTree
EX, PARTS, SHEET, OUT, *K = sys.argv[sys.argv.index('--') + 1:]; BAND, BANDS = map(int, K[0].split('/')) if K else (0, 1); m = Model(EX); d = json.load(open(PARTS + '/parts.json')); new = {e['guid']: e['file'] for e in d['meshes']}; N = 2048; TOP, END = (N // 2 * BAND // BANDS * 2, N // 2 * (BAND + 1) // BANDS * 2); got = {}; shy = np.load(PARTS + '/guests.npz') if os.path.exists(PARTS + '/guests.npz') else {}
def geo(i):
    g = m.nodes[i]['mesh']
    if g not in got: got[g] = read(f'{PARTS}/{new[g]}') if g in new else m.mesh(i)
    return got[g]
def place(i, g): R = m.world[i][:3, :3]; return g.v @ R.T + m.world[i][:3, 3], g.n @ np.linalg.inv(R)
want = {'engine': ('PROTO5AT_template', 'PROTO5AT_interactables'), 'cab': ('PROTO5AT_interior', 'PROTO5AT_interactables', 'PROTO5AT_template'), 'tender': ('PROTO5AT_tender_template', 'PROTO5AT_tender_interactables')}[SHEET]
P, Nn, UV, T, ID, G, GO, names, allv, allt = [], [], [], [], [], [], [], [], [], []; k = kk = 0
for i, p in enumerate(m.path):
    n = m.nodes[i]
    if not n['mesh'] or n['mesh'].startswith('builtin') or n['lod'] or not n['render'] or p.split('/')[0] not in want or 'exploded' in p: continue
    g = geo(i); v, nn = place(i, g)
    if m.shown(i) and 'Glare' not in p and 'plate anchor' not in p and any(n['materials']): allv.append(v); allt.append(g.tris + kk); kk += len(v)      # the lamps' glow planes, the stand-ins for the game's number boards and switched-off parts throw no shade
    for j, q in enumerate(n['materials']):
        if not q or f'5AT_{SHEET}_surface' not in q or 0 not in g.uv or j >= len(g.sub) or not len(g.sub[j]): continue
        name = '/'.join(p.split('/')[-2:]) if 'native' in n['name'] else p.split('/')[-1] ; name = name.split('/native')[0]
        if name not in names: names.append(name)
        P.append(v); file = new[n['mesh']][:-5] if n['mesh'] in new else ''
        for L, w in ((G, ''), (GO, 'own ')): q = np.zeros(len(v), bool); q[shy[w + file] if w + file in shy else []] = True; L.append(q)
        Nn.append(nn); UV.append(g.uv[0][:, :2]); T.append(g.sub[j] + k); ID.append(np.full(len(g.sub[j]), names.index(name))); k += len(v)
for e in d['fresh']:
    if e['lod'] == 0: g = read(f"{PARTS}/{e['file']}"); allv.append(g.v); allt.append(g.tris + kk); kk += len(g.v)
P, Nn, UV, T, ID, G, GO = map(np.concatenate, (P, Nn, UV, T, ID, G, GO)); Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9); bvh = BVHTree.FromPolygons([Vector(q) for q in np.concatenate(allv)], [tuple(map(int, t)) for t in np.concatenate(allt)])
q = P[T]; area = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1); key = np.unique(np.round(P, 4), axis=0, return_inverse=True)[1].reshape(-1); par = np.arange(key.max() + 1); E = key[T]
while True:                                                                      # joins triangles that share a corner into pieces
    low = par[E].min(1); was = par.copy(); [np.minimum.at(par, E[:, c], low) for c in range(3)]; par = par[par]
    if (par == was).all(): break
piece = par[E[:, 0]]; whole = np.bincount(piece, area); c = q.mean(1); f = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); f /= np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-12); f *= np.where(np.einsum('ij,ij->i', f, Nn[T].mean(1)) < 0, -1, 1)[:, None]; seen = np.full(len(T), 2); spots = [(1 / 3, 1 / 3, 1 / 3), (.8, .1, .1), (.1, .8, .1), (.1, .1, .8), (.45, .45, .1), (.45, .1, .45), (.1, .45, .45)]; ways = [(1, 0, 0)] + [(.6, .8, .4 + 1.2566 * i) for i in range(5)]
uv = UV * [N, -N] + [-.5, N - .5]; high = uv[T][:, :, 1]; mine = (high.max(1) > TOP - 2) & (high.min(1) < END + 2)      # the faces that can touch this band
for t in np.flatnonzero((area > 1e-5) & mine):                                             # how much of the open air a face sees from its best spot: 0 none, 1 little, 2 enough
    n = f[t]; u = np.cross(n, (0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); v = np.cross(n, u); D = [Vector(n * a + (u * math.cos(b) + v * math.sin(b)) * e) for a, e, b in ways]; best = 0
    for w in spots[:1 if area[t] < 2e-4 else 7]:
        o = Vector(w[0] * q[t, 0] + w[1] * q[t, 1] + w[2] * q[t, 2] + n * .003); k = 0
        for r in D:
            k += bvh.ray_cast(o, r, 4.)[3] is None
            if k == 2: break
        best = max(best, k)
        if best == 2: break
    seen[t] = best
order = np.lexsort((area, piece, whole[piece], seen, GO[T].all(1), ~G[T].any(1))); order = order[mine[order]]; own = np.full((END - TOP, N), -1, np.int32); B = np.zeros((END - TOP, N, 2), np.float32); own2, B2 = own.copy(), B.copy(); uv = uv - [0, TOP]
def claim(y, x, t, s, r):                                                       # the last one keeps the pixel; the visible one before it is remembered
    was = own[y, x]; k = (was >= 0) & (piece[was] != piece[t]) & (seen[was] > 0); own2[y[k], x[k]] = was[k]; B2[y[k], x[k]] = B[y[k], x[k]]; own[y, x] = t; B[y, x] = np.stack([s, r], 1)
for t in order:                                                                  # where several share a patch, the part it was given to keeps it; then what can be seen wins over what is hidden, then the biggest piece; one that only borrows never does
    a, b, c = uv[T[t]]; x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)) - 1, 0).astype(int); x1, y1 = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)) + 1, (N - 1, END - TOP - 1)).astype(int); D = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
    if abs(D) < 3:                                                               # so narrow on the sheet that no pixel's middle falls inside: take the pixels it runs through
        k = int(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) * 1.5) + 2; h = np.linspace(0, 1, k); s, r = np.r_[h, 0 * h, h, .33], np.r_[0 * h, h, 1 - h, .33]; g = np.rint(a + s[:, None] * (b - a) + r[:, None] * (c - a)).astype(int); ok = (g >= 0).all(1) & (g < (N, END - TOP)).all(1); g, j = np.unique(g[ok], axis=0, return_index=True); claim(g[:, 1], g[:, 0], t, s[ok][j], r[ok][j])
    if abs(D) < 1e-6 or x1 < x0 or y1 < y0: continue
    x, y = np.meshgrid(np.arange(x0, x1 + 1) - a[0], np.arange(y0, y1 + 1) - a[1]); s = (x * (c[1] - a[1]) - y * (c[0] - a[0])) / D; r = (y * (b[0] - a[0]) - x * (b[1] - a[1])) / D; e = .6 / max(math.sqrt(abs(D)), 1.2); ok = (s > -e) & (r > -e) & (s + r < 1 + e)
    if ok.any(): h = np.nonzero(ok); claim(h[0] + y0, h[1] + x0, t, s[ok], r[ok])
def spread(own, B):
    on = own >= 0; t = T[own[on]]; b = np.clip(B[on], 0, 1); w = np.c_[1 - b.sum(1), b]; pos = np.zeros((*own.shape, 3), np.float32); nrm = pos.copy(); pos[on] = (P[t] * w[..., None]).sum(1); nn = (Nn[t] * w[..., None]).sum(1); nrm[on] = nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9); part = np.full(own.shape, -1, np.int16); part[on] = ID[own[on]]; return pos, nrm, part
pos, nrm, part = spread(own, B); pos2, nrm2, part2 = spread(own2, B2); on = own >= 0
# corners, edges and what hangs above, on every second pixel
rng = np.random.default_rng(3); g = np.pi * (3 - 5 ** .5); RAYS = 16; ray = [np.array([math.cos(i * g) * math.sqrt((i + .5) / RAYS), math.sin(i * g) * math.sqrt((i + .5) / RAYS), math.sqrt(1 - (i + .5) / RAYS)]) for i in range(RAYS)]
half = np.zeros(((END - TOP) // 2, N // 2, 3), np.float32); half[..., 0] = 1; half[..., 2] = 9; swap = np.zeros(half.shape[:2], bool)
def light(p, n):
    u = np.cross(n, (0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); v = np.cross(n, u); o = Vector(p + n * .004); a = 0
    for r in ray: h = bvh.ray_cast(o, Vector(u * r[0] + v * r[1] + n * r[2]), .45)[3]; a += 1 if h is None else h / .45
    return a / RAYS, u, v
for y in range(0, END - TOP, 2):
    for x in np.nonzero(on[y, ::2])[0]:
        p, n = pos[y, x * 2].astype(float), nrm[y, x * 2].astype(float); a, u, v = light(p, n)
        if a < .12 and part2[y, x * 2] >= 0:                                     # buried here, but another part shows the same patch in the open: paint it for that one
            p2, n2 = pos2[y, x * 2].astype(float), nrm2[y, x * 2].astype(float); a2, u2, v2 = light(p2, n2)
            if a2 > a + .15 and n @ n2 > .8: p, n, a, u, v = p2, n2, a2, u2, v2; swap[y // 2, x] = True
        e = 0; o = Vector(p - n * .003)
        for q in range(6): c = math.cos(q * 1.0472 + .3); s = math.sin(q * 1.0472 + .3); e += bvh.ray_cast(o, Vector((u * c + v * s) * .97 - n * .24), .016)[3] is not None
        h = bvh.ray_cast(Vector(p + n * .008), Vector((0, 1, 0)), .9)[3] if n[1] > -.3 else 0; half[y // 2, x] = a, e / 6, 9 if h is None else h
w = swap.repeat(2, 0).repeat(2, 1) & (part2 >= 0); pos[w], nrm[w], part[w] = pos2[w], nrm2[w], part2[w]
np.savez(OUT, pos=pos, nrm=nrm.astype(np.float16), part=part, half=half.astype(np.float16), given=w.sum(), names=np.array(names))
