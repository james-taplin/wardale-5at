"""Handrails beside the cab doors and the front steps, where 1.2 had none (the tender ladders have hooped rails of their own). They stand where W13Ladders.cs puts the solid rails that guide a climbing player."""
import numpy as np
from mathutils import Vector
from forge import *
BODY = {}


def prepare(m):
    """The painted surfaces the rails are bolted to, each in its own vehicle's coordinates."""
    for home in ('PROTO5AT_template',):
        root = np.linalg.inv(m.world[next(i for i, p in enumerate(m.path) if p == home)]); BODY[home] = []
        for i in m.find(home + '/', 0):
            if m.nodes[i]['render'] and 'glass' not in m.path[i].lower(): v = m.placed(i); BODY[home].append(tree(v @ root[:3, :3].T + root[:3, 3], m.mesh(i).tris))


def wall(home, start, d):
    """Where a line from the rail meets the vehicle, and the way that surface faces."""
    hits = [h for t in BODY[home] for h in [t.ray_cast(Vector(start), Vector(d), .45)] if h[0]]; assert hits, f'no surface behind a rail bracket: {home} {start}'
    h = min(hits, key=lambda q: q[3]); n = np.array(h[1]); return np.array(h[0]), n if n @ np.array(d) < 0 else -n


def bracket(p, home, at, d):
    at = np.array(at, float); d = np.array(d, float); q, n = wall(home, at + d * .02, d); z = frame(q, n)
    p.add(lathe([(.030, -.004), (.030, .006), (.014, .011), (.0115, .020)], seg(14)), z, 35, only=1); p.always(tube([q - d * .004, at], .0105, seg(8, 5), cap=False), None, 40); p.add(ball(.0235, seg(14)), frame(at, d), 60, only=1)
    if Q == 0:
        u = np.cross(n, [0, 1, 0]); u /= np.linalg.norm(u); w = np.cross(n, u)
        for a in (-1, 1): p.add(nut(.013, .006), frame(q + n * .006 + w * a * .0205, n), 30)


def Q_(): import forge; return forge.Q


def post(p, home, s, x, z, low, high, brackets):
    p.always(tube([(s * x, low, z), (s * x, high, z)], .0155, seg(12, 6)), None, 40)
    for y in (low, high): p.add(ball(.0225, seg(14)), frame((s * x, y, z), (0, 1, 0)), 60, only=1)
    for y in brackets: bracket(p, home, (s * x, y, z), (-s, 0, 0))


def edits():
    global Q; Q = Q_(); a = 'PROTO5AT_template'; loco = Part()
    for s in (-1, 1):
        for z in (-4.78, -4.09): post(loco, a, s, 1.385, z, 1.16, 2.94, (1.26, 2.06, 2.84))
        for z in (5.78, 6.56): post(loco, a, s, 1.42, z, .86, 2.04, (.95, 1.52))
    return {}, {'Handrails': ('steel', loco)}
