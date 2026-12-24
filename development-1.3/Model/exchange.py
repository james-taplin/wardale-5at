"""Reads the model as Unity exports it (tools/w13.sh model): node tree, meshes and materials, in Unity's own axes (metres, X right, Y up, Z forward, clockwise triangles)."""
import json, struct, os, numpy as np


def quat(q):
    x, y, z, w = q['x'], q['y'], q['z'], q['w']
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


class Mesh:
    """v, n: (N,3); uv: {channel: (N,d)}; sub: list of (T,3) index arrays."""
    def __init__(s, v, n, uv, sub): s.v, s.n, s.uv, s.sub = v, n, uv, sub
    @property
    def tris(s): return np.concatenate([q for q in s.sub if len(q)]) if any(len(q) for q in s.sub) else np.zeros((0, 3), int)


def read(path):
    b = open(path, 'rb').read(); p = 0
    def i():
        nonlocal p; r = struct.unpack_from('<i', b, p)[0]; p += 4; return r
    def f(n, d):
        nonlocal p; r = np.frombuffer(b, '<f4', n * d, p).reshape(n, d).astype(float); p += 4 * n * d; return r
    n = i(); v, nn = f(n, 3), f(n, 3); t = i(); f(t, 4); uv = {}
    for _ in range(i()): c, d = i(), i(); uv[c] = f(n, 4)[:, :d]
    sub = []
    for _ in range(i()):
        kind, c = i(), i(); q = np.frombuffer(b, '<i4', c, p); p += 4 * c; sub.append(q.reshape(-1, 3).astype(int) if kind == 0 else np.zeros((0, 3), int))
    return Mesh(v, nn, uv, sub)


def write(path, m):
    with open(path, 'wb') as f:
        n = len(m.v); f.write(struct.pack('<i', n)); f.write(m.v.astype('<f4').tobytes()); f.write(m.n.astype('<f4').tobytes()); f.write(struct.pack('<i', 0)); f.write(struct.pack('<i', len(m.uv)))
        for c, u in sorted(m.uv.items()): q = np.zeros((n, 4), '<f4'); q[:, :u.shape[1]] = u; f.write(struct.pack('<ii', c, u.shape[1])); f.write(q.tobytes())
        f.write(struct.pack('<i', len(m.sub)))
        for q in m.sub: f.write(struct.pack('<ii', 0, q.size)); f.write(q.astype('<i4').tobytes())


def opened(g, world, hole, near, far):
    """A mesh with a convex opening cut through its upright side plates. hole: counter-clockwise (z, y) in engine axes; near, far: the plates' distance from the middle. Everything the vertices carry is carried over to the new corners, so the paint does not move."""
    w = g.v @ world[:3, :3].T + world[:3, 3]; H = np.array(hole, float); weights, corners, count = [], [], len(g.v); sub = []
    for tris in g.sub:
        keep = []
        for t in tris:
            q = w[t]; ax = np.abs(q[:, 0])
            if ax.min() < near or ax.max() > far: keep.append(t); continue
            flat = q[:, [2, 1]]; left = np.eye(3); out = []                                      # corners as shares of the old triangle's corners
            for a, b in zip(H, np.roll(H, -1, 0)):
                s = (left @ flat - a) @ np.array([a[1] - b[1], b[0] - a[0]]) / np.linalg.norm(b - a); inside, outside = [], []
                for i in range(len(left)):
                    j = (i + 1) % len(left); (inside if s[i] >= 0 else outside).append(left[i])
                    if (s[i] >= 0) != (s[j] >= 0): c = left[i] + (left[j] - left[i]) * s[i] / (s[i] - s[j]); inside.append(c); outside.append(c)
                if len(outside) > 2: out.append(outside)
                left = np.array(inside)
                if len(left) < 3: break
            if len(left) < 3: keep.append(t); continue                                           # does not reach into the opening
            for poly in out:
                ids = list(range(count, count + len(poly))); count += len(poly); weights += poly; corners += [t] * len(poly); keep += [np.array([ids[0], ids[i], ids[i + 1]]) for i in range(1, len(poly) - 1) if np.linalg.norm(np.cross((poly[i] - poly[0]) @ q, (poly[i + 1] - poly[0]) @ q)) > 1e-10]
        sub.append(np.array(keep, int).reshape(-1, 3))
    if not weights: return g
    W, C = np.array(weights), np.array(corners); mix = lambda a: np.concatenate([a, np.einsum('ij,ijk->ik', W, a[C])]); return Mesh(mix(g.v), mix(g.n), {c: mix(u) for c, u in g.uv.items()}, sub)


class Model:
    def __init__(s, folder):
        s.dir = folder; d = json.load(open(os.path.join(folder, 'model.json'))); s.nodes = d['nodes']; s.files = {m['guid']: m for m in d['meshes']}; s.materials = {m['path']: m for m in d['materials']}; s._mesh = {}; s.world = []
        for n in s.nodes:
            M = np.eye(4); M[:3, :3] = quat(n['rotation']) * np.array([n['scale'][k] for k in 'xyz']); M[:3, 3] = [n['position'][k] for k in 'xyz']; s.world.append(M if n['parent'] < 0 else s.world[n['parent']] @ M)
        s.path = []
        for n in s.nodes: s.path.append(n['name'] if n['parent'] < 0 else s.path[n['parent']] + '/' + n['name'])
    def mesh(s, i):
        g = s.nodes[i]['mesh']
        if not g: return None
        if g not in s._mesh: s._mesh[g] = read(os.path.join(s.dir, s.files[g]['file']))
        return s._mesh[g]
    def shown(s, i):
        while i >= 0:
            if not s.nodes[i]['active']: return False
            i = s.nodes[i]['parent']
        return True
    def find(s, text, lod=None, meshes=True): return [i for i, p in enumerate(s.path) if text in p and (not meshes or s.nodes[i]['mesh']) and (lod is None or s.nodes[i]['lod'] == lod)]
    def placed(s, i): m = s.mesh(i); M = s.world[i]; return m.v @ M[:3, :3].T + M[:3, 3]
