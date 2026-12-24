"""Turns the shapes in gear.py (and later the others) into mesh files for Unity.
blender -b -P build.py -- EXCHANGE OUT [only these nodes]
Jobs that share OUT each write their own parts list; tools/w13.sh gear runs several at once."""
import sys, os, json, time, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exchange import *; import forge, gear, frame, boiler, cab, tender; from forge import Paint, shade, shade_part, tree
A = sys.argv[sys.argv.index('--') + 1:]; m = Model(A[0]); out = A[1]; only = A[2:]; os.makedirs(out, exist_ok=True); edits, count, start = [], {}, time.time()
def asked(file, P, i, before=0):
    """Leaves the wishes for free paint beside the shape. before: corners of the old mesh that come first."""
    f = f'{out}/{file[:-5]}.ask.npz'; k = next((k for k in ('engine', 'tender', 'cab') if any(f'5AT_{k}_surface' in q for q in m.nodes[i]['materials'])), None)
    if P.ask and k: np.savez(f, ask=np.array([q[:4] for q in P.ask], float), key=np.array([q[4] for q in P.ask]), of=np.r_[np.full(before, -1), P.of], sheet=k)
    elif os.path.exists(f): os.remove(f)
for q in (0, 1, 2):
    forge.Q = q
    for name, part in gear.replaced().items():
        if only and name not in only: continue
        root = next(i for i, p in enumerate(m.path) if p.endswith('/' + name) and p.startswith('PROTO5AT') and '_template/' in p and 'exploded' not in p.lower()); node = {m.nodes[i]['lod']: i for i in m.find(m.path[root] + '/', None) if 'Oil' not in m.path[i] and m.nodes[i]['render']}
        if q not in node: continue
        old = m.mesh(node[0]); own = np.linalg.inv(m.world[root]); M = own @ m.world[node[0]]; P = Paint(old.v @ M[:3, :3].T + M[:3, 3], old.uv[0][:, :2], old.tris)
        v, n, t, solid, rules = part.finish(); src, uv, t = P.map(v, n, t, solid, rules); v, n = v[src], n[src]; ao = shade_part(part, v, n, t, solid, (), (40, 24, 16)[q])
        back = np.linalg.inv(own @ m.world[node[q]]); assert np.allclose(back[:3, :3] @ back[:3, :3].T, np.eye(3), atol=1e-3), name
        guid = m.nodes[node[q]]['mesh']; file = f'{name}_{q}.mesh'; write(f'{out}/{file}', Mesh(v @ back[:3, :3].T + back[:3, 3], n @ back[:3, :3].T, {0: uv, 2: np.c_[ao, np.zeros(len(v)), np.full(len(v), 4.)]}, [t])); asked(file, P, node[0]); edits.append(dict(guid=guid, file=file, node=name, lod=q)); count.setdefault(name, []).append((len(t), len(old.tris) if q == 0 else len(m.mesh(node[q]).tris)))
def pieces(v, t):
    """Number of the separate piece each triangle belongs to."""
    key = np.unique(np.round(v, 4), axis=0, return_inverse=True)[1].reshape(-1); par = list(range(key.max() + 1))
    def root(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b, c in key[t]: ra, rb, rc = root(a), root(b), root(c); par[rb] = ra; par[rc] = ra
    return np.array([root(a) for a in key[t[:, 0]]])
def veiled(P, boxes):
    """The same paint without the old pieces inside these boxes, so that nothing new picks up their colour by accident."""
    c = pieces(P.v, P.tri); go = np.zeros(len(c), bool)
    for u in np.unique(c):
        p = P.v[P.tri[c == u]].reshape(-1, 3); lo, hi = p.min(0), p.max(0)
        if any(np.all(lo >= np.array(a) - .012) and np.all(hi <= np.array(b) + .012) for a, b in boxes): go |= c == u
    R = Paint(P.v, P.uv, P.tri[~go]); R.full = P; return R
fresh = []; NONE = type('', (), dict(ask=[]))
boiler.prepare(m, m.placed(next(i for i in m.find('PROTO5AT_template/Model/5AT/engine/boiler/', 0) if m.nodes[i]['render'])))
def nodes(group, q): return [i for i, p in enumerate(m.path) if p == group.replace('*', str(q)) and m.nodes[i]['mesh']] if '*' in group else [i for i in m.find(group + '/', q) if m.nodes[i]['render']]
for group, hole, near, far in cab.OPENINGS:
    for i in m.find(group + '/'): m._mesh[m.nodes[i]['mesh']] = opened(m.mesh(i), m.world[i], hole, near, far)
cab.prepare(m); around = [tree(m.placed(i), m.mesh(i).tris) for g in cab.AROUND for i in nodes(g, 0)]
for book in (frame, boiler, cab, tender):
    if only and not any(book.__name__ + ':' in o for o in only) and not (book is frame and any(o.startswith('chassis') for o in only)): continue
    for q in (0, 1, 2):
        forge.Q = q; fixed, new = book.edits()
        for group, (drop, add, *veil) in fixed.items():
            if only and group.split('/')[-1] not in only and book.__name__ + ':' + group.split('/')[-1] not in only: continue
            here = nodes(group, q); world = {i: m.placed(i) for i in here}; cover = []
            for i in here:                                                                # what stays, and what goes
                t = m.mesh(i).tris; c = pieces(world[i], t); go = np.zeros(len(t), bool)
                for u in np.unique(c):
                    p = world[i][t[c == u]].reshape(-1, 3); lo, hi = p.min(0), p.max(0)
                    if lo[0] < 0: lo[0], hi[0] = abs(p[:, 0]).min(), abs(p[:, 0]).max()
                    if any(np.all(lo >= np.array(a) - .012) and np.all(hi <= np.array(b) + .012) for a, b in drop): go |= c == u
                cover.append((i, t, go))
            made, slot_of = {}, {}
            for i, t, go in cover:
                slot = int(m.path[i].split('slot_')[1][0]) if 'slot_' in m.path[i] else 0
                if slot in add and add[slot].solids: made[i] = add[slot].finish(); slot_of[i] = slot
            shadow = [tree(world[i], t[~go]) for i, t, go in cover if (~go).any()]
            for i, t, go in cover:
                old = m.mesh(i); keep = np.unique(t[~go]); at = np.full(len(old.v), -1); at[keep] = np.arange(len(keep)); v, n, u0, u2, tri = old.v[keep], old.n[keep], (old.uv[0][keep][:, :2] if 0 in old.uv else np.zeros((len(keep), 2))), (old.uv[2][keep][:, :3] if 2 in old.uv else np.tile([1., 0, 4], (len(keep), 1))), [at[s[~np.isin(np.arange(k0, k0 + len(s)), np.flatnonzero(go))]] for s, k0 in zip(old.sub, np.cumsum([0] + [len(s) for s in old.sub]))]; was = len(t)
                if i in made:
                    a, b, c, solid, rules = made[i]; near = nodes(group, 0)[0] if '*' in group else next((j for j in nodes(group, 0) if m.path[j].split('/')[-1] == m.path[i].split('/')[-1]), nodes(group, 0)[0]); nm = m.mesh(near); P = Paint(m.placed(near), nm.uv[0][:, :2], nm.tris); P = veiled(P, veil[0]) if veil else P; src, uv, c = P.map(a, b, c, solid, rules); a, b = a[src], b[src]; ao = shade_part(add[slot_of[i]], a, b, c, solid, shadow, (40, 24, 16)[q]); back = np.linalg.inv(m.world[i]); flip = np.linalg.det(back[:3, :3]) < 0
                    tri[0] = np.concatenate([tri[0], (c[:, ::-1] if flip else c) + len(v)]); v = np.concatenate([v, a @ back[:3, :3].T + back[:3, 3]]); n = np.concatenate([n, b @ back[:3, :3].T]); u0 = np.concatenate([u0, uv]); u2 = np.concatenate([u2, np.c_[ao, np.zeros(len(a)), np.full(len(a), 4.)]])
                elif not go.any(): continue
                g = m.nodes[i]['mesh']; name = group.split('/')[-1].replace('*', '').replace(' ', '_') + '_' + m.path[i].split('/')[-1][:19].replace(' ', '_') + f'_{q}.mesh'; write(f'{out}/{name}', Mesh(v, n, {0: u0, 2: u2}, tri)); asked(name, P if i in made else NONE, i, len(v) - (len(P.of) if i in made else 0)); edits.append(dict(guid=g, file=name, node=group, lod=q)); count.setdefault(name[:-7], []).append((sum(len(s) for s in tri), was))
        for name, (stuff, part, *home) in new.items():
            if only and name not in only and book.__name__ + ':new' not in only: continue
            if not part.solids or part.finish() is None: continue
            v, n, t, solid, _ = part.finish(); ao = shade_part(part, v, n, t, solid, around if book is cab else (), (32, 16, 8)[q]); file = f'new_{name.replace(" ", "_")}_{q}.mesh'; k = np.abs(n).argmax(1); own = np.zeros(len(v), int); own[t] = solid[:, None]; shift = np.random.default_rng(7).random((solid.max() + 1, 2))[own]      # paint in metres, seen along the nearest axis; each piece starts somewhere else in the grain
            write(f'{out}/{file}', Mesh(v, n, {0: np.where(k[:, None] == 0, v[:, [2, 1]], np.where(k[:, None] == 1, v[:, [0, 2]], v[:, [0, 1]])) + shift, 2: np.c_[ao, np.zeros(len(v)), np.full(len(v), 4.)]}, [t])); fresh.append(dict(home=home[0] if home else 'PROTO5AT_template', name=name, stuff=stuff, lod=q, file=file)); count.setdefault('new ' + name, []).append((len(t), 0))
json.dump(dict(meshes=edits, fresh=fresh), open(f'{out}/parts{"_" + "".join(x for x in only[0] if x.isalnum()) if only else ""}.json', 'w'), indent=0)
for k, c in count.items(): print('W13', k, ' '.join(f'{a} (was {b})' for a, b in c), f'{time.time() - start:.0f} s')
