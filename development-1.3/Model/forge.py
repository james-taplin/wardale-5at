"""Shapes for the 1.3 model. Runs inside Blender (for its polygon filling and ray casting) but works in Unity's axes: metres, X right, Y up, Z forward.
A Part collects solids. Every solid is closed, so its faces can be turned outward by its volume. Normals are shared across edges flatter than the solid's smoothing angle."""
import numpy as np, math
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from mathutils.bvhtree import BVHTree
Q = 0                                                     # 0 near, 1 middle, 2 far; every shape asks seg() how fine to be


def seg(n, least=6): return max(least, int(round(n * (1, .55, .32)[Q] / 2)) * 2)
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-12)
def frame(o, z, x=None):
    """A place to build in: origin o, local Z along z, local X as near x as possible."""
    z = unit(z); x = np.asarray(x if x is not None else ((0, 1, 0) if abs(z[1]) < .9 else (0, 0, 1)), float); x = unit(x - z * (x @ z)); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, o; return M
def move(v, M): return np.asarray(v, float) @ M[:3, :3].T + M[:3, 3]


def flip(c):
    if not isinstance(c, tuple) or c[0] == 'uv': return c
    k = np.array([-1., 1, 1])
    if c[0] == 'lay': return ('lay', lambda p, m, f=c[1]: f(np.asarray(p) * k, np.asarray(m) * k), c[2], c[3])
    return (c[0], lambda p, f=c[1]: f(np.asarray(p) * k) * k) if c[0] in ('like', 'old') else (c[0], np.asarray(c[1]) * k)


class Part:
    def __init__(s): s.solids = []
    def add(s, vf, M=None, smooth=35, paint='near', only=0):
        """paint: 'near' takes the paint of the old surface behind each face; ('spot', point) gives the whole solid the paint of one place, and with 'under' behind it the sheet there stays the paint of what lies beneath; ('like', function) looks at the old surface at function(position); ('old', function) does the same but may also use old pieces that are otherwise kept out; ('uv', place) names the place on the sheet itself; ('lay', function, place, name) lays the solid out itself, in metres from the middle of its patch: everything with one name shares a patch near that place; only: the last level of detail that still has it."""
        if Q > only: return s
        v, f = vf; v = np.asarray(v, float); v = move(v, M) if M is not None else v; s.solids.append((v, f, smooth, paint, only >= 9)); return s
    def always(s, vf, M=None, smooth=35, paint='near'): return s.add(vf, M, smooth, paint, only=9)
    def mirrored(s):
        p = Part(); p.solids = [(v * [-1, 1, 1], f, a, flip(c), big) for v, f, a, c, big in s.solids]; return p
    def join(s, *others):
        for o in others: s.solids += o.solids
        return s
    def finish(s):
        """-> v, n, triangles (M,3), solid number per triangle, paint rules."""
        V, N, T, S, rules = [], [], [], [], []; base = 0
        s.big = []
        for k, (v, f, angle, paint, big) in enumerate(s.solids):
            t = np.array([(q[0], q[i], q[i + 1]) for q in f for i in range(1, len(q) - 1)], int); src = np.concatenate([[i] * (len(q) - 2) for i, q in enumerate(f)]); p = v[t]; c = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); mid = v.mean(0)
            if np.einsum('ij,ij->', p[:, 0] - mid, c) < 0: t = t[:, ::-1]; c = -c
            area = np.linalg.norm(c, axis=1); ok = area > 1e-11; t, c, area, src = t[ok], c[ok], area[ok], src[ok]
            if not len(t): continue
            g = c / area[:, None]; key = np.unique(np.round(v, 6), axis=0, return_inverse=True)[1].reshape(-1)[t]            # one face normal per polygon, so flat polygons stay flat
            order = {}; C = math.cos(math.radians(angle)); near = [[] for _ in range(key.max() + 1)]
            for ti in range(len(t)):
                for a in key[ti]: near[a].append(ti)
            out = np.zeros((len(t), 3, 3))
            for a, L in enumerate(near):
                if not L: continue
                L = np.array(L); G = g[L]; same = G @ G.T >= C - 1e-6; n = same @ (G * area[L][:, None]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
                for j, ti in enumerate(L): out[ti, key[ti] == a] = n[j]
            corner = np.concatenate([v[t].reshape(-1, 3), out.reshape(-1, 3)], 1); u, idx = np.unique(np.round(corner, 5), axis=0, return_inverse=True); V.append(u[:, :3]); N.append(u[:, 3:]); T.append(idx.reshape(-1, 3) + base); S.append(np.full(len(t), len(rules))); rules.append(paint); s.big.append(big); base += len(u)
        if not V: return None
        return np.concatenate(V), np.concatenate(N), np.concatenate(T), np.concatenate(S), rules


# ---------- outlines (counter-clockwise lists of 2D points)
def arc(cx, cy, r, a0, a1, n): return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def circle(r, n=None, cx=0, cy=0): n = n or seg(32); return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
def rect(w, h, r=0, cx=0, cy=0, n=3):
    if r <= 0: return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
    a, b = w / 2 - r, h / 2 - r; n = max(1, n - Q); return arc(cx + a, cy + b, r, 0, 90, n) + arc(cx - a, cy + b, r, 90, 180, n) + arc(cx - a, cy - b, r, 180, 270, n) + arc(cx + a, cy - b, r, 270, 360, n)
def ccw(p): p = [tuple(q) for q in p]; return p if sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) > 0 else p[::-1]
def inset(p, d):
    """The outline moved inward by d."""
    p = np.array(p); a = np.roll(p, 1, 0); b = np.roll(p, -1, 0); e0 = p - a; e1 = b - p; e0 /= np.linalg.norm(e0, axis=1, keepdims=True) + 1e-12; e1 /= np.linalg.norm(e1, axis=1, keepdims=True) + 1e-12; n0 = np.c_[-e0[:, 1], e0[:, 0]]; n1 = np.c_[-e1[:, 1], e1[:, 0]]; m = n0 + n1; m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-12; k = 1 / np.maximum((m * n0).sum(1), .4); return [tuple(q) for q in p + m * (d * k)[:, None]]
def clean(p, d=1e-4):
    """Drops repeated points."""
    out = []
    for q in p:
        if not out or math.hypot(q[0] - out[-1][0], q[1] - out[-1][1]) > d: out.append(q)
    if math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= d: out.pop()
    return out
def sym(half): return ccw([(x, h) for x, h in half] + [(x, -h) for x, h in half[::-1]])
def rounded(p, r, n=4):
    """A closed outline with its corners rounded; r is one radius or one for each corner."""
    p = [np.array(q, float) for q in p]; out = []; n = max(2, n - Q)
    for i, q in enumerate(p):
        a, b = p[i - 1] - q, p[(i + 1) % len(p)] - q; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb; th = math.acos(max(-1, min(1, a @ b))); R = r if np.isscalar(r) else r[i]
        if R <= 0 or math.pi - th < .02: out.append(tuple(q)); continue
        d = min(R / math.tan(th / 2), .48 * la, .48 * lb); R = d * math.tan(th / 2); m = a + b; c = q + m / np.linalg.norm(m) * (R / math.sin(th / 2)); u, w = q + a * d - c, q + b * d - c; full = math.pi - th; e = w - u * ((u @ w) / (u @ u)); e /= np.linalg.norm(e); out += [tuple(c + u * math.cos(full * k / n) + e * R * math.sin(full * k / n)) for k in range(n + 1)]
    return out
def fill(loops):
    """Triangles between an outer loop and any holes; numbers count through the loops in order."""
    return [t for t in tessellate_polygon([[Vector((x, y, 0)) for x, y in l] for l in loops])]
def capsule(r0, r1, length, n=None, neck=None):
    """Outline of a link: an eye of radius r0 at the origin, r1 at (length,0). neck: list of (x, half height) for the shank between them."""
    n = n or seg(20, 4)
    if neck is None: a = math.degrees(math.acos(max(-1, min(1, (r0 - r1) / length)))); return arc(length, 0, r1, -a, a, n) + arc(0, 0, r0, a, 360 - a, n)
    x0, h0 = neck[0]; x1, h1 = neck[-1]; a0 = math.degrees(math.asin(min(1, h0 / r0))); a1 = math.degrees(math.asin(min(1, h1 / r1)))
    H = lambda x: float(np.interp(x, [q[0] for q in neck], [q[1] for q in neck])); e0, e1 = r0 * 1.3, length - r1 * 1.3; neck = sorted([(x, h) for x, h in neck if not (abs(x - e0) < .004 or abs(x - e1) < .004)] + ([(e0, H(e0)), (e1, H(e1))] if e0 < e1 else []))                              # a point just clear of each eye keeps the shading of the shank clean
    up = [(x, h) for x, h in neck if r0 * math.cos(math.radians(a0)) < x < length - r1 * math.cos(math.radians(a1))]
    return arc(length, 0, r1, -180 + a1, 180 - a1, n) + up[::-1] + arc(0, 0, r0, a0, 360 - a0, n) + [(x, -h) for x, h in up]


# ---------- solids
def lathe(profile, n=None, loop=False, a0=0, a1=360):
    """profile: (radius, height) points turned about local Z. loop: the profile is a closed ring section; otherwise open ends are capped."""
    n = n or seg(32); full = abs(a1 - a0) >= 359.9; m = n if full else n + 1; ang = np.radians(a0 + (a1 - a0) * np.arange(m) / n); v, rows = [], []
    for r, h in profile:
        if r < 1e-7: rows.append([len(v)] * m); v.append((0, 0, h))
        else: rows.append(list(range(len(v), len(v) + m))); v += [(r * math.cos(a), r * math.sin(a), h) for a in ang]
    f = []; k = len(rows); pairs = [(i, i + 1) for i in range(k - 1)] + ([(k - 1, 0)] if loop else [])
    for i, j in pairs:
        for a in range(n):
            b = (a + 1) % m; q = [rows[i][a], rows[i][b], rows[j][b], rows[j][a]]; q = [x for z, x in enumerate(q) if x != q[z - 1]]
            if len(q) > 2: f.append(tuple(q))
    if not loop:
        for row, flip in ((rows[0], True), (rows[-1], False)):
            if len(set(row)) > 2: f.append(tuple(row[::-1] if flip else row))
    if not full:
        poly = [r[0] for r in rows]; end = [r[-1] for r in rows]; pts = [(profile[i][0], profile[i][1]) for i in range(k)]; sign = sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(k))
        for t in fill([pts]): f += [tuple(poly[x] for x in t), tuple(end[x] for x in t[::-1])]
        return orient(np.array(v), f)
    return np.array(v), f


def orient(v, f):
    """Makes neighbouring faces agree, for shapes put together from separately filled caps."""
    key = np.unique(np.round(v, 6), axis=0, return_inverse=True)[1].reshape(-1); edge = {}; f = [tuple(q) for q in f if len(set(key[list(q)])) > 2]
    for i, q in enumerate(f):
        for a in range(len(q)): edge.setdefault(frozenset((key[q[a - 1]], key[q[a]])), []).append((i, key[q[a - 1]], key[q[a]]))
    done = [0] * len(f)
    for s in range(len(f)):
        if done[s]: continue
        done[s] = 1; todo = [s]
        while todo:
            i = todo.pop(); q = f[i]
            for a in range(len(q)):
                x, y = key[q[a - 1]], key[q[a]]
                if done[i] < 0: x, y = y, x
                for j, c, d in edge[frozenset((x, y))]:
                    if not done[j]: done[j] = -1 if (c, d) == (x, y) else 1; todo.append(j)
    return v, [q if d > 0 else q[::-1] for q, d in zip(f, done)]


def plate(outline, t, c=0, holes=(), pockets=(), back=()):
    """A flat piece in local XY from z=0 to z=t with bevelled outer edges c. holes go through; pockets are (outline, depth) cut into the z=t face, back the same in the z=0 face."""
    o = ccw(clean(outline)); holes = [ccw(h) for h in holes]; v, f = [], []
    def ring(p, z): i = len(v); v.extend((x, y, z) for x, y in p); return list(range(i, i + len(p)))
    def wall(a, b): n = len(a); f.extend((a[i - 1], a[i], b[i], b[i - 1]) for i in range(n))
    if Q > 1: c = 0
    lo = ring(o, c); hi = ring(o, t - c); wall(lo, hi); bot, top = lo, hi; ob = ot = o
    if c > 0: ob = ot = inset(o, c); bot = ring(ob, 0); wall(bot, lo); top = ring(ot, t); wall(hi, top)
    hb, ht = [], []
    for h in holes: a, b = ring(h, 0), ring(h, t); wall(b, a); hb.append(a); ht.append(b)
    for face, loop, line, cuts, z, sgn, rings in ((1, top, ot, pockets, t, -1, ht), (0, bot, ob, back, 0, 1, hb)):
        loops, ids = [line], list(loop)
        for h, r in zip(holes, rings): loops.append(h); ids += r
        for p, depth in cuts:
            p = ccw(p); a = ring(p, z); q = inset(p, depth * .35); b = ring(q, z + sgn * depth); wall(b, a) if face else wall(a, b); loops.append(p); ids += a
            f.extend(tuple(b[x] for x in tri) for tri in fill([q]))
        f.extend(tuple(ids[x] for x in tri) for tri in fill(loops))
    return orient(np.array(v), f)


def loft(rows, cap0=False, cap1=False, loop=False):
    """A skin over rows of equally many points, each row a closed line."""
    m = len(rows[0]); v = np.concatenate([np.asarray(r, float) for r in rows]); k = len(rows); f = []
    for i in range(k if loop else k - 1): a, b = i * m, (i + 1) % k * m; f += [(a + j, a + (j + 1) % m, b + (j + 1) % m, b + j) for j in range(m)]
    if cap0: f.append(tuple(range(m))[::-1])
    if cap1: f.append(tuple(range((k - 1) * m, k * m)))
    return v, f


def box(sx, sy, sz, c=0): v, f = plate(rect(sx, sy, c), sz, c * .8); return v - [0, 0, sz / 2], f
def bar(a, b, w, h, c=0, up=(0, 1, 0)):
    """A rectangular bar from a to b: w across, h along 'up'."""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); v, f = plate(rect(h, w, c, n=1), L, 0); return move(v, frame(a, b - a, up)), f


def smooth_path(points, bend, n=4):
    """Rounds the corners of a line of points."""
    p = [np.array(q, float) for q in points]; n = max(2, n - Q); out = [p[0]]
    for i in range(1, len(p) - 1):
        a, b = p[i - 1] - p[i], p[i + 1] - p[i]; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb; th = math.acos(max(-1, min(1, a @ b)))
        if abs(th - math.pi) < .02: continue
        r = bend if np.isscalar(bend) else bend[i - 1]; d = min(r / math.tan(th / 2), .49 * la, .49 * lb); r = d * math.tan(th / 2); c = p[i] + unit(a + b) * (r / math.sin(th / 2)); u = p[i] + a * d - c; w = p[i] + b * d - c; full = math.pi - th; e = unit(w - u * ((u @ w) / (u @ u)))
        out += [c + u * math.cos(full * k / n) + e * r * math.sin(full * k / n) for k in range(n + 1)]
    return out + [p[-1]]


def tube(points, r, n=None, bend=None, cap=True, radii=None):
    """A pipe along a line of points, corners rounded to 'bend'."""
    p = smooth_path(points, bend) if bend else [np.array(q, float) for q in points]; n = n or seg(10, 5); d = [unit(p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]) for i in range(len(p))]; M = frame(p[0], d[0]); x = M[:3, 0]; v, f = [], []
    for i, q in enumerate(p):
        x = unit(x - d[i] * (x @ d[i])); y = np.cross(d[i], x); R = r if radii is None else radii[i]; v += [q + R * (x * math.cos(2 * math.pi * k / n) + y * math.sin(2 * math.pi * k / n)) for k in range(n)]
        if i: f += [((i - 1) * n + k, (i - 1) * n + (k + 1) % n, i * n + (k + 1) % n, i * n + k) for k in range(n)]
    f += [tuple(range(n))[::-1], tuple(range((len(p) - 1) * n, len(p) * n))]; return np.array(v), f


def hexagon(af): r = af / math.sqrt(3); return [(r * math.cos(math.radians(60 * i)), r * math.sin(math.radians(60 * i))) for i in range(6)]
def nut(af, h): return plate(hexagon(af), h, min(.12 * af, .3 * h)) if Q == 0 else plate(hexagon(af), h)
def rivet(d, h=None, n=8): r = d / 2; h = h or .7 * r; return lathe([(r, 0), (r * .8, h * .7), (0, h)], n)
def ball(r, n=None): n = n or seg(16); k = max(4, n // 2); return lathe([(r * math.sin(math.pi * i / k) if 0 < i < k else 0, -r * math.cos(math.pi * i / k)) for i in range(k + 1)], n)


# ---------- paint coordinates and shading
class Paint:
    """Finds the paint for new faces on the old painted surface, so that every existing skin still lands where it did."""
    def __init__(s, v, uv, tri):
        s.full = s; s.v, s.uv, s.tri = v, uv, tri; s.tree = BVHTree.FromPolygons([Vector(q) for q in v], [tuple(map(int, t)) for t in tri]); p = v[tri]; c = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); s.n = c / (np.linalg.norm(c, axis=1, keepdims=True) + 1e-15)
        key = np.unique(np.round(np.c_[v, uv], 5), axis=0, return_inverse=True)[1].reshape(-1); par = list(range(key.max() + 1))
        def root(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        for a, b, c in key[tri]: ra, rb, rc = root(a), root(b), root(c); par[rb] = ra; par[root(c)] = ra
        s.island = np.array([root(a) for a in key[tri[:, 0]]]); s.trees = {}
        a, b = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]; A = np.linalg.norm(np.cross(a, b), axis=1); q = uv[tri]; e, g = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; B = abs(e[:, 0] * g[:, 1] - e[:, 1] * g[:, 0]); k = np.sqrt(B / np.maximum(A, 1e-12)); o = np.argsort(k); s.scale = float(k[o][np.searchsorted(np.cumsum(A[o]), A.sum() / 2)])       # sheet widths to the metre
    def settle(s, v, tri, solid, rules, U):
        """A face that stands square to the old surface would drag a single line of paint across itself. Such faces are laid out at true scale and ask for a patch of their own, near where they would have looked; place.py hands the patches out once every shape is made."""
        p = v[tri]; a, b = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]; n = np.cross(a, b); A = np.linalg.norm(n, axis=1) / 2; x = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12); y = np.cross(n / np.maximum(2 * A, 1e-15)[:, None], x); ax, bx, by = (a * x).sum(1), (b * x).sum(1), (b * y).sum(1); d = np.maximum(ax * by, 1e-15); e, g = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]; J = np.stack([e * (by / d)[:, None], (g * ax[:, None] - e * bx[:, None]) / d[:, None]], 2); f = (J ** 2).sum((1, 2)); det = abs(J[:, 0, 0] * J[:, 1, 1] - J[:, 0, 1] * J[:, 1, 0]); least = np.sqrt(np.maximum(f - np.sqrt(np.maximum(f * f - 4 * det * det, 0)), 0) / 2)
        poor = least < .4 * s.scale; k = np.abs(n).argmax(1); side_ = 2 * k + (np.take_along_axis(n, k[:, None], 1)[:, 0] > 0); key = solid * 6 + side_; order = np.argsort(key, kind='stable'); cuts = np.flatnonzero(np.diff(key[order])) + 1
        groups = [g for g in np.split(order, cuts) if not (isinstance(rules[solid[g[0]]], tuple)) and A[g][poor[g]].sum() > .3 * A[g].sum()]
        for g in groups:
            i, j = ((2, 1), (2, 0), (0, 1))[side_[g[0]] // 2]; q = p[g][:, :, [i, j]]; lo, hi = q.min((0, 1)), q.max((0, 1)); big = g[A[g].argmax()]; here = np.clip(U[big].mean(0), .002, .998); U[g] = here + (q - (lo + hi) / 2) * s.scale; s.wish(g, U, here)
    def wish(s, g, U, here, key=''):
        """Faces g want a free patch near 'here'; all faces that give the same key share one."""
        s.part_of[g] = len(s.ask); s.ask.append((here[0], here[1], *(2 * np.abs(U[g] - here).max((0, 1))), key))
    def at(s, f, p):
        a, b, c = s.v[s.tri[f]]; u, w, q = b - a, c - a, p - a; uu, uw, ww, qu, qw = u @ u, u @ w, w @ w, q @ u, q @ w; d = uu * ww - uw * uw
        if abs(d) < 1e-18: return s.uv[s.tri[f][0]]
        y = np.clip((ww * qu - uw * qw) / d, -.4, 1.4); z = np.clip((uu * qw - uw * qu) / d, -.4, 1.4); A, B, C = s.uv[s.tri[f]]; return A + y * (B - A) + z * (C - A)
    def face(s, p, n):
        """The old face best standing for a new one at p looking along n."""
        best = None
        for loc, _, f, d in s.tree.find_nearest_range(Vector(p), .03) or []:
            q = d + .05 * (1 - float(s.n[f] @ n)); best = min(best, (q, f)) if best else (q, f)
        return best[1] if best else s.tree.find_nearest(Vector(p))[2]
    def on(s, island, p):
        if island not in s.trees: ids = np.flatnonzero(s.island == island); s.trees[island] = (ids, BVHTree.FromPolygons([Vector(q) for q in s.v], [tuple(map(int, t)) for t in s.tri[ids]]))
        ids, tree = s.trees[island]; loc, _, f, _ = tree.find_nearest(Vector(p)); return s.at(ids[f], np.array(loc))
    def map(s, v, n, tri, solid, rules, grain=.02):
        """-> new vertex order (index list), uv, triangles. Each triangle takes its paint from one old piece; vertices split where neighbours take theirs from different places."""
        out, src, uv, T, spot, all_, lay = {}, [], [], np.zeros_like(tri), {}, np.zeros((len(tri), 3, 2)), {}; s.ask, s.part_of, of = [], np.full(len(tri), -1), []
        for t, ids in enumerate(tri):
            r = rules[solid[t]]; q = v[ids]
            if isinstance(r, tuple) and r[0] == 'uv': d = q - spot.setdefault(solid[t], q.mean(0)); U = np.asarray(r[1], float) + np.c_[d[:, 2] + .5 * d[:, 0], d[:, 1] + .5 * d[:, 0]] * .0005
            elif isinstance(r, tuple) and r[0] == 'lay': m = q.mean(0); U = np.asarray(r[2]) + np.array([r[1](p, m) for p in q]) * s.scale; lay.setdefault((r[2], r[3]), []).append(t)
            elif isinstance(r, tuple) and r[0] == 'spot':
                if solid[t] not in spot: loc, _, f, _ = s.tree.find_nearest(Vector(np.asarray(r[1], float))); spot[solid[t]] = (s.at(f, np.array(loc)), np.asarray(r[1], float))
                base, p0 = spot[solid[t]]; d = q - p0; U = base + np.clip(np.c_[d[:, 2] + .5 * d[:, 0], d[:, 1] + .5 * d[:, 0]] * grain, -.004, .004)
            else:
                if isinstance(r, tuple): q = np.array([r[1](p) for p in q])
                z = s.full if isinstance(r, tuple) and r[0] == 'old' else s; m = q.mean(0); g = unit(np.cross(q[1] - q[0], q[2] - q[0])); f = z.face(m, g); a, b, c = z.v[z.tri[f]]; A, B, C = z.uv[z.tri[f]]; u, w = b - a, c - a; uu, uw, ww = u @ u, u @ w, w @ w; D = uu * ww - uw * uw
                def flat(p): d = p - a; x, y = d @ u, d @ w; return A + (ww * x - uw * y) / D * (B - A) + (uu * y - uw * x) / D * (C - A)
                here = z.at(f, m); k = math.sqrt(abs((B - A)[0] * (C - A)[1] - (B - A)[1] * (C - A)[0]) / max(math.sqrt(max(D, 0)), 1e-12)); U = []
                for p in q:
                    e = z.on(z.island[f], p); reach = k * np.linalg.norm(p - m)
                    if np.linalg.norm(e - here) > 2.2 * reach + .003 and D > 1e-14: e = flat(p); e = here + (e - here) * min(1, 1.5 * reach / (np.linalg.norm(e - here) + 1e-9))      # across a seam: carry on from the middle of the triangle instead
                    U.append(e)
            all_[t] = U
        if Q == 0: s.settle(v, tri, solid, rules, all_)                                      # from afar the plain paint does
        for (here, key), g in lay.items(): s.wish(np.array(g), all_, np.asarray(here), key)
        for k, r in enumerate(rules):
            if isinstance(r, tuple) and r[0] == 'spot' and 'under' in r and k in spot: s.wish(np.flatnonzero(np.asarray(solid) == k), all_, spot[k][0], '=')      # stays where it is, as a guest
        for t, ids in enumerate(tri):
            U = all_[t]
            for j, i in enumerate(ids):
                key = (i, round(U[j][0], 4), round(U[j][1], 4), s.part_of[t])
                if key not in out: out[key] = len(src); src.append(i); uv.append(U[j]); of.append(s.part_of[t])
                T[t, j] = out[key]
        s.of = np.array(of, int); return np.array(src), np.array(uv), T


def hemisphere(n):
    k = np.arange(n) + .5; r = np.sqrt(k / n); a = math.pi * (1 + 5 ** .5) * k; return np.c_[r * np.cos(a), r * np.sin(a), np.sqrt(1 - k / n)]


def shade(v, n, trees, rays=40, reach=.9, lift=.0015, floor=.18):
    """How open each vertex is to the light, 0 to 1. trees: the shapes that can shadow it. Nearby cover counts more than far cover."""
    H = hemisphere(rays); out = np.ones(len(v)); key, idx = np.unique(np.round(np.c_[v, n * .5], 3), axis=0, return_inverse=True); idx = idx.reshape(-1); first = np.full(len(key), -1); first[idx[::-1]] = np.arange(len(v))[::-1]; val = np.ones(len(key))
    for j, i in enumerate(first):
        z = n[i]; x = unit(np.cross(z, (0, 1, 0) if abs(z[1]) < .9 else (1, 0, 0))); y = np.cross(z, x); D = H @ np.array([x, y, z]); o = Vector(v[i] + z * lift); s = 0.
        for d in D:
            d = Vector(d); near = reach
            for t in trees:
                h = t.ray_cast(o, d, near)[3]
                if h is not None: near = h
            s += (near / reach) ** .7
        val[j] = s / rays
    return floor + (1 - floor) * np.clip(val[idx] * 1.12, 0, 1)


def shade_part(part, v, n, t, solid, old=(), rays=40):
    """Shading for a finished part. Bolts and other small things are shaded by everything, but do not smear their own shadow over the big sheets they sit on, whose corners are far apart."""
    big = np.array(part.big, bool)[solid]; large = np.zeros(len(v), bool); large[t[big]] = True; out = np.ones(len(v)); every = list(old) + [tree(v, t)]
    if large.any(): out[large] = shade(v[large], n[large], list(old) + [tree(v, t[big])], rays)
    if (~large).any(): out[~large] = shade(v[~large], n[~large], every, rays)
    return out


def tree(v, tri): return BVHTree.FromPolygons([Vector(q) for q in v], [tuple(map(int, t)) for t in tri])
