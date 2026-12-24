"""Boiler, smokebox, chimney, dome, heaters and their fittings, to the Wardale elevation (7.72 mm to the pixel). Engine axes; angles run from the right-hand side up over the top.
The firebox keeps the old outline, which the cab, ashpan and controls fit; the rest follows the drawing: parallel smokebox .832 in radius, tapered barrel, firebox front with a proper shoulder, two cylindrical feedwater heaters."""
from forge import *; import forge
from frame import block, bolt, ringed, xy, yz
CY = 2.617; OLD = {}
def prepare(m, placed):
    """Reads the old firebox outline once."""
    i = next(i for i in m.find('PROTO5AT_template/Model/5AT/engine/boiler/', 0) if m.nodes[i]['render']); OLD['tree'] = tree(placed, m.mesh(i).tris); OLD['r'] = {}
def firebox(a, z):
    z = min(z, -.40); key = (round(a, 5), round(z, 3))
    if key not in OLD['r']: d = Vector((math.cos(a), math.sin(a), 0)); r = [h for h in (OLD['tree'].ray_cast(Vector((0, CY, z)) + d * .5, d, 1.5)[3],) if h]; OLD['r'][key] = .5 + r[0] if r else 1.
    return OLD['r'][key]
TAPER = [(-.20, .985), (.05, .977), (.99, .927), (1.75, .888), (3.62, .846)]
def barrel(z): return .832 if z > 3.62 else float(np.interp(z, [q[0] for q in TAPER], [q[1] for q in TAPER]))
def surface(a, z): return firebox(a, z) if z <= -.10 else barrel(z)
def point(a, z, up=0.): r = surface(a, z) + up; return np.array([r * math.cos(a), CY + r * math.sin(a), z])
def side(y, z, off=0.):
    """x of the cladding at a height, plus off along the surface."""
    lo, hi = 0., 1.4
    for _ in range(40):
        x = (lo + hi) / 2; r = math.hypot(x, y - CY); lo, hi = (x, hi) if r < surface(math.atan2(y - CY, x), z) else (lo, x)
    return lo + off
def on(a, z, up=0.):
    """A place to build on the cladding: local Z straight out, local X towards the front."""
    p = point(a, z, up); e = .02; t = unit(point(a + e, z) - point(a - e, z)); w = unit(point(a, z + e) - point(a, z - e)); return frame(p, np.cross(w, t) * (1 if np.cross(w, t) @ [math.cos(a), math.sin(a), 0] > 0 else -1), (0, 0, 1))
def ring(z, up, n, f=None): return [np.array([(f(a) if f else surface(a, z) + up) * math.cos(a), CY + (f(a) if f else surface(a, z) + up) * math.sin(a), z]) for a in np.arange(n) * 2 * math.pi / n]


def shell():
    p = Part(); n = seg(112, 28); mid = lambda a, b, k: [a + (b - a) * i / k for i in range(1, k)]; rows = [ring(6.14, 0, n, lambda a: .78), ring(6.14, 0, n, lambda a: .840), ring(6.095, 0, n, lambda a: .840), ring(6.09, 0, n)]
    zs = mid(6.09, 3.63, seg(10, 2)) + [3.63]; rows += [ring(z, 0, n) for z in zs] + [ring(3.622, 0, n, lambda a: .832), ring(3.615, 0, n, lambda a: .847)]; rows += [ring(z, 0, n) for z in mid(3.615, .06, seg(16, 4)) + [.06]]
    for i in range(1, 7): t = i / 6 * math.pi / 2; z = .055 - .15 * (1 - math.cos(t)); rows.append(ring(z, 0, n, lambda a: .977 + (firebox(a, -.4) - .977) * math.sin(t)))                                              # the firebox front, rounded over its edge
    rows += [ring(z, 0, n) for z in (-.25, -.40, -.65, -.9, -1.15, -1.4, -1.7, -2.0, -2.35, -2.70)]; p.always(loft(rows), None, 38)
    R = .875; zc = 5.87; k = seg(18, 6); like = ('like', old_door); door = [(.790, 6.146), (.806, 6.150), (.806, 6.178), (.798, 6.184), (.784, 6.186)] + [(R * math.sin(t), zc + R * math.cos(t)) for t in np.linspace(math.asin(.776 / R), 0, k)]; door[-1] = (0, zc + R); p.always(lathe(door, n), at_axis(), 32, like)
    return p
def at_axis(z=0.): return np.array([[1, 0, 0, 0], [0, 1, 0, CY], [0, 0, 1, z], [0, 0, 0, 1.]])
def old_door(p):
    r = math.hypot(p[0], p[1] - CY); k = min(1, r / .80) * .722 / max(r, 1e-6); q = min(1, r / .80); return np.array([p[0] * k, CY + (p[1] - CY) * k, 6.49 + .30 * math.sqrt(max(0, 1 - q * q))])


def bands():
    p = Part(); n = seg(112, 28)
    for z, w, zo, ro in ((3.56, .036, 3.7425, .8785), (2.43, .036, 2.6425, .9435), (1.096, .036, 1.4425, .9685), (-.145, .036, .5425, .9865), (-1.30, .030, .5425, .9865)):
        def band(q, z=z, w=w, zo=zo, ro=ro): r = max(math.hypot(q[0], q[1] - CY), 1e-6); return np.array([q[0] / r * ro, CY + (q[1] - CY) / r * ro, zo + (q[2] - z) * .0215 / w])                  # each band keeps the paint of an old band
        p.always(loft([ring(z + w, -.002, n), ring(z + w - .003, .0065, n), ring(z - w + .003, .0065, n), ring(z - w, -.002, n)], loop=True), None, 40, ('old', band))
        for a in (-.42, math.pi + .42): M = on(a, z, .006); p.add(box(.050, .050, .020, .004), M @ xy(.008), 30); p.add(tube([(0, -.05, .016), (0, .05, .016)], .007, 6), M, 40); p.add(nut(.022, .010), M @ frame((0, .026, .016), (0, 1, 0)), 25)
    for z in (6.115, 3.665): 
        for i in range(44): a = -1.0 + (math.pi + 2.0) * i / 43; p.add(rivet(.022, .007, 6), on(a, z, .008 if z > 6 else 0), 60)
    for i in range(18): a = 2 * math.pi * (i + .5) / 18; M = at_axis(6.150) @ np.array([[math.cos(a), -math.sin(a), 0, .818 * math.cos(a)], [math.sin(a), math.cos(a), 0, .818 * math.sin(a)], [0, 0, 1, 0], [0, 0, 0, 1.]]); p.add(box(.050, .036, .022, .004), M @ xy(.028), 30); p.add(nut(.024, .012), M @ xy(.038), 25)          # the dogs that hold the door
    for y in (2.40, 2.84):                                                                                      # hinges on the left
        x = -math.sqrt(.806 ** 2 - (y - CY) ** 2); p.add(tube([(x - .030, y - .05, 6.165), (x - .030, y + .05, 6.165)], .016, 10), None, 40); p.add(block(x - .034, x + .20, y - .028, y + .028, 6.176, 6.200, .004), None, 30)
    for z in (-.60, -1.02, -1.45, -1.88):                                                                          # washout plugs
        for a in (math.asin(.355 / .97), math.pi - math.asin(.355 / .97)): M = on(a, z); p.add(lathe([(.056, 0), (.056, .008), (.050, .012), (.034, .012), (.034, .008), (.024, .008)], seg(20)), M, 30); p.add(plate(rect(.026, .026, .003), .030, .003), M @ xy(.006), 25)
    for z, a0 in ((4.9, .30), (2.95, .62), (1.75, .62), (.55, .62), (-.75, .95)):                                   # rows of cladding screws along the lap of each sheet
        for s in (0, 1):
            for i in range(7): a = -.30 if not s else math.pi + .30; p.add(rivet(.012, .003, 6), on(a, z + .075 * (i - 3) * 1.6), 60)
    return p


def backhead():
    """Bolted flange and lap strips on the backhead."""
    p = Part(); z = -2.7300; D = lambda x, y: frame((x, y, z), (0, 0, -1), (1, 0, 0)); a = np.radians(np.arange(-52, 233, 5.5))
    for t in a[np.sin(a) > -.32]: r = firebox(t, -2.5) - .040; x, y = r * math.cos(t), CY + r * math.sin(t); p.add(nut(.022, .010), D(x, y), 25)
    for y, x0, x1 in ((2.232, -.77, .77), (1.795, -.60, .60)): p.add(block(x0, x1, y - .016, y + .016, z - .004, z + .002, .001), None, 30); [p.add(rivet(.012, .004, 6), frame((x, y, z - .004), (0, 0, -1)), 60) for x in np.arange(x0 + .03, x1, .0755)]
    for x in np.arange(-.70, .71, .14):
        for y in (2.03, 1.50) if abs(x) < .6 else (2.03,): p.add(lathe([(.017, 0), (.017, .005), (.011, .009), (0, .010)], 10), D(x, y), 40)                    # stay caps
    return p


HX, HY, HR = .435, 3.432, .236
def heater_paint(s, path=None):
    """A patch rolled right round the drum, with the end caps and the bent pipe following on along its length."""
    c = np.array([s * HX, HY]); seg_ = [np.asarray(q, float) for q in path] if path else None
    def drum(p): d = p[:2] - c; r = math.hypot(*d); z = p[2]; return math.atan2(d[1], d[0]), z - max(HR - r, 0) if z < 1.95 else z + max(HR - r, 0) if z > 3.83 else z
    def pipe(p):
        best = None; run = 0
        for a, b in zip(seg_[:-1], seg_[1:]):
            k = np.linalg.norm(b - a); w = (b - a) / k; h = np.clip((p - a) @ w, 0, k); d = p - a - h * w; n = unit(np.array([0, w[2], -w[1]])); q = (d @ d, math.atan2(d @ n, d[0]), 4.156 + run + h); best = min(best, q) if best else q; run += k
        return best[1:]
    f = pipe if path else drum
    def lay(p, m):
        a, l = f(np.asarray(p, float)); a0, _ = f(np.asarray(m, float)); a0 = (a0 + math.pi / 2) % (2 * math.pi); a = (a + math.pi / 2) % (2 * math.pi)
        if math.hypot(p[0] - c[0], p[1] - c[1]) < 1e-4: a = a0
        a = a0 + (a - a0 + math.pi) % (2 * math.pi) - math.pi; return np.array([min(max(a - math.pi, -3.25), 3.25) * HR, 3.103 - l])
    return ('lay', lay, (1913 / 2048, 1304 / 2048), f'heater {s}')
def heaters():
    """Two feedwater heaters behind the chimney, each a flanged cylinder with a bent exhaust pipe into the smokebox."""
    p = Part(); n = seg(48, 14)
    for s in (1, -1):
        M = np.array([[1, 0, 0, s * HX], [0, 1, 0, HY], [0, 0, 1, 0], [0, 0, 0, 1.]]); like = heater_paint(s)
        p.always(lathe([(0, 1.752), (.09, 1.760), (.160, 1.790), (.206, 1.842), (.226, 1.905), (.228, 1.93), (.250, 1.932), (.250, 1.975), (.236, 1.978), (.236, 2.03), (.236, 2.30), (.2365, 2.7), (.2365, 3.1), (.236, 3.50), (.236, 3.74), (.236, 3.795), (.250, 3.798), (.250, 3.846), (.232, 3.849), (.226, 3.90), (.200, 3.965), (.150, 4.020), (.112, 4.040), (0, 4.044)], n), M, 30, like)
        for z in (2.42, 3.26): p.always(lathe([(.2355, z - .030), (.243, z - .028), (.243, z + .028), (.2355, z + .030)], n), M, 40, like)
        for z, d in ((1.975, 1), (3.798, -1)):
            for i in range(16): a = -.6 + (math.pi + 1.2) * i / 15; p.add(nut(.018, .009), M @ np.array([[1, 0, 0, .2435 * math.cos(a)], [0, 1, 0, .2435 * math.sin(a)], [0, 0, d, z], [0, 0, 0, 1.]]) if d > 0 else M @ np.array([[1, 0, 0, .2435 * math.cos(a)], [0, -1, 0, .2435 * math.sin(a)], [0, 0, -1, z], [0, 0, 0, 1.]]), 25, like)
        pts = [(s * HX, HY + .010, 4.02), (s * HX, HY + .010, 4.215), (s * (HX + .005), 3.12, 4.300)]; p.always(tube(pts, .100, seg(24, 10), bend=.15), None, 40, heater_paint(s, pts))
        p.always(lathe([(.100, 4.036), (.136, 4.038), (.136, 4.062), (.100, 4.066)], seg(28, 10)), M @ np.array([[1, 0, 0, 0], [0, 1, 0, .010], [0, 0, 1, 0], [0, 0, 0, 1.]]), 30, like); q = on(math.atan2(3.33 - CY, HX) if s > 0 else math.pi - math.atan2(3.33 - CY, HX), 4.285, -.006); p.always(lathe([(.150, 0), (.150, .016), (.144, .022), (.09, .022)], seg(32, 10)), q, 30)
        for i in range(8): a = math.pi / 4 * i; p.add(nut(.018, .009), M @ np.array([[1, 0, 0, .119 * math.cos(a)], [0, 1, 0, .010 + .119 * math.sin(a)], [0, 0, 1, 4.062], [0, 0, 0, 1.]]), 25, like); p.add(nut(.018, .009), q @ np.array([[1, 0, 0, .130 * math.cos(a)], [0, 1, 0, .130 * math.sin(a)], [0, 0, 1, .020], [0, 0, 0, 1.]]), 25)
        for z in (2.15, 3.62): p.always(block(s * HX - .20, s * HX + .20, 3.10, 3.34, z - .035, z + .035, .004), None, 30)
    return p


def stadium(L, W, n, z=0.):
    """Points of a round-ended oblong, L half its length along Z, W half its width, starting on the right and going to the back."""
    out = []; b = L - W; k = n // 2
    for i in range(k + 1): t = -math.pi / 2 + math.pi * i / k; out.append((W * math.sin(t) * -1, -b - W * math.cos(t)))
    for i in range(k + 1): t = -math.pi / 2 + math.pi * i / k; out.append((W * math.sin(t), b + W * math.cos(t)))
    return [(x, z + q) for x, q in out]
def chimney():
    """Double chimney: skirt laid on the smokebox, tapered body, wide lip with a rim above it, and two flues."""
    p = Part(); zc = 5.118; n = seg(40, 14); rows = []; top = lambda x: CY + math.sqrt(max(0, barrel(5) ** 2 - x * x))
    for L, W, k in ((.640, .345, 0), (.612, .318, .10), (.575, .282, .32), (.545, .256, .62), (.525, .240, 1.)): base = stadium(L, W, n, zc); rows.append([np.array([x, (top(x) + .004) * (1 - k) + 3.515 * k, z]) for x, z in base])
    for L, W, y in ((.512, .230, 3.56), (.520, .234, 3.64), (.536, .246, 3.72), (.552, .262, 3.772), (.612, .330, 3.782), (.617, .336, 3.790), (.617, .336, 3.832), (.612, .331, 3.840), (.556, .272, 3.842), (.548, .264, 3.850), (.548, .264, 3.905), (.542, .258, 3.914)): rows.append([np.array([x, y, z]) for x, z in stadium(L, W, n, zc)])
    v, f = loft(rows); v = list(v); m = len(rows[0]); start = (len(rows) - 1) * m; outer = [(x, z) for x, _, z in rows[-1]]; loops = [outer]; ids = list(range(start, start + m)); k = seg(32, 10)
    for c in (-.268, .268):
        ring_ = [(.186 * math.cos(2 * math.pi * i / k), zc + c + .186 * math.sin(2 * math.pi * i / k)) for i in range(k)]; loops.append(ring_); a = len(v); v += [np.array([x, 3.914, z]) for x, z in ring_]; b = len(v); v += [np.array([x * .93, 3.42, zc + c + (z - zc - c) * .93]) for x, z in ring_]; f += [(a + i, a + (i + 1) % k, b + (i + 1) % k, b + i) for i in range(k)] + [tuple(range(b, b + k))]; ids += list(range(a, a + k))
    f += [tuple(ids[x] for x in t) for t in fill(loops)]; p.always(orient(np.array(v), f), None, 32)
    for i, (x, z) in enumerate(stadium(.622, .328, 24, zc)):
        if i % 2 == 0 and abs(x) > .02: a = math.atan2(top(x) - CY, x); p.add(nut(.026, .012), on(a, z, .010), 25)
    return p


def dome():
    """Low, flat-topped cover with a skirt that sweeps out on to the barrel."""
    p = Part(); zc = .49; n = seg(56, 16); rows = []; ang = np.arange(n) * 2 * math.pi / n; top = lambda x, z: CY + math.sqrt(max(0, barrel(z) ** 2 - x * x))
    def row(r, y=None, k=None): return [np.array([r * math.cos(a), y if y is not None else 0, zc + r * math.sin(a)]) for a in ang]
    for t in np.linspace(0, 1, seg(8, 3) + 1):
        q = []
        for a in ang:
            c, s = math.cos(a), math.sin(a); B = np.array([.535 * c, top(.535 * c, zc + .535 * s) + .003, zc + .535 * s]); C = np.array([.425 * c, top(.425 * c, zc + .425 * s) + .010, zc + .425 * s]); T = np.array([.400 * c, 3.665, zc + .400 * s]); q.append(B * (1 - t) ** 2 + C * 2 * t * (1 - t) + T * t * t)
        rows.append(q)
    rows += [row(r, y) for r, y in ((.396, 3.715), (.388, 3.752), (.370, 3.784), (.340, 3.806), (.300, 3.819), (.20, 3.826), (.08, 3.828))]; p.always(loft(rows, cap1=True), None, 40)
    p.add(lathe([(.030, -.004), (.030, .010), (.022, .014)], 14), frame((0, 3.826, zc), (0, 1, 0)), 30); p.add(nut(.030, .014), frame((0, 3.838, zc), (0, 1, 0)), 25); return p


def rails():
    """One handrail on each side, at the height the drawing gives."""
    p = Part(); y = 3.19
    for s in (1, -1):
        posts = (3.53, 2.19, .795, -.54, -1.70); pts = [(s * side(y, 3.70, .090), y, 3.70)] + [(s * side(y, z, .090), y, z) for z in (2.8, 1.9, 1.0, .30)] + [(s * side(y, -.40, .090), y, -.12), (s * side(y, -.8, .090), y, -.8), (s * side(y, -1.75, .090), y, -1.75)]
        p.always(tube(pts, .0145, seg(12, 6), bend=.12), None, 40); [p.add(ball(.021, 12), frame(q, (0, 0, 1)), 60) for q in (pts[0], pts[-1])]
        for z in posts: x = side(y, z); q = (s * (x + .090), y, z); d = (s, 0, 0); p.add(lathe([(.030, 0), (.030, .006), (.016, .010), (.011, .024), (.011, .066), (.022, .078)], seg(14)), frame((s * (x - .006), y, z), d), 35, only=1); p.add(ball(.0245, seg(14)), frame(q, d), 60, only=1)
    return p


def valves():
    """Safety valves and the hooter, where the old ones stood."""
    p = Part()
    for x in (-.130, .130): p.add(lathe([(.082, 3.585), (.082, 3.632), (.058, 3.638), (.058, 3.668), (.072, 3.674), (.072, 3.690), (.052, 3.694), (.052, 3.706), (.070, 3.710), (.070, 3.726), (.050, 3.730), (.050, 3.742), (.066, 3.746), (.066, 3.764), (.040, 3.772), (.022, 3.790), (.022, 3.812), (.012, 3.816), (.012, 3.846), (0, 3.848)], seg(24)), np.array([[1, 0, 0, x], [0, 0, 1, 0], [0, -1, 0, -1.48], [0, 0, 0, 1.]]), 30, only=2); ringed(p, np.array([[1, 0, 0, x], [0, 0, 1, 3.632], [0, -1, 0, -1.48], [0, 0, 0, 1.]]), .070, 8, .016)
    p.add(lathe([(.060, 3.585), (.060, 3.612), (.026, 3.618), (.026, 3.690), (.034, 3.694), (.034, 3.712), (.050, 3.722), (.057, 3.728), (.057, 3.738), (.044, 3.740), (.044, 3.746), (.057, 3.750), (.059, 3.930), (.050, 3.946), (.014, 3.952), (.014, 3.966), (0, 3.968)], seg(24)), np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, -1.72], [0, 0, 0, 1.]]), 32, only=2); return p


def clacks():
    """Feed clack valves on the leading barrel section, with their delivery pipes."""
    p = Part()
    for s in (1, -1):
        a = .50 if s > 0 else math.pi - .50; M = on(a, 3.02); p.add(lathe([(.080, -.004), (.080, .014), (.050, .020), (.046, .060)], seg(24)), M, 32, only=1); ringed(p, M @ xy(.014), .066, 8, .015); q = (M @ np.array([0, 0, .100, 1]))[:3]
        p.add(lathe([(.030, -.105), (.030, -.080), (.050, -.075), (.050, .065), (.056, .068), (.056, .090), (.036, .094), (.030, .108), (0, .110)], seg(24)), frame(q, (0, 1, 0)), 32, only=1); p.add(nut(.056, .022), frame(q + [0, .094, 0], (0, 1, 0)), 25); p.add(nut(.068, .026), frame(q - [0, .106, 0], (0, -1, 0)), 25)
        down = [q - [0, .10, 0]] + [np.array([s * side(y, 3.02, o), y, 3.02]) for y, o in ((2.95, .108), (2.86, .108), (2.72, .070), (2.60, .040), (2.50, .040), (2.40, .040), (2.30, .040), (2.20, .040))]; p.add(tube(down, .030, seg(12), bend=.06), None, 40, only=1)
    return p


def flanges(p, q, d, r):
    """A pair of bolted pipe flanges at q."""
    M = frame(q, d); p.add(lathe([(r * 1.10, -.022), (r * 1.62, -.020), (r * 1.62, -.002), (r * 1.52, 0), (r * 1.62, .002), (r * 1.62, .020), (r * 1.10, .022)], seg(20, 8)), M, 32, only=1); ringed(p, M @ xy(.018), r * 1.36, 6, .012)
def strap(p, q, r, s):
    """A band round a pipe, with its foot on the cladding."""
    p.add(tube([q - [0, 0, .014], q + [0, 0, .014]], r + .004, seg(14)), None, 40, only=1); p.add(block(min(q[0], q[0] - s * (r + .030)), max(q[0], q[0] - s * (r + .030)), q[1] - .013, q[1] + .013, q[2] - .013, q[2] + .013, .002), None, 30)
def outward(y, z, s=1):
    """Which way the cladding faces."""
    d = .01; t = np.array([side(y + d, z) - side(y - d, z), 2 * d]); return unit([s * t[1], -t[0], 0])
def entry(p, q, d, r): p.add(lathe([(r, -.004), (r * 1.75, -.004), (r * 1.75, .009), (r * 1.15, .012), (r * 1.10, .022)], seg(20, 8)), frame(q, d), 32, only=1); ringed(p, frame(q + d * .009, d), r * 1.45, 6, .010)
def steam_pipe():
    """Steam pipe from the dome straight down the barrel into the running plate. The drawing takes it forward to the smokebox just below the handrail and back along the firebox just above it;
    side by side the two look like a double railing, which James did not want, so nothing runs beside the handrail."""
    p = Part(); s = -1; r = .029; zd = .49; R = barrel(zd) + r + .010; round_ = lambda a: np.array([s * R * math.cos(math.radians(a)), CY + R * math.sin(math.radians(a)), zd]); foot = 2.215
    pts = [np.array([s * .390, 3.535, zd]), np.array([s * .600, 3.535, zd])] + [round_(a) for a in (46, 40, 34, 28, 22, 16, 10, 4, -2, -8, -14, -20)]; pts.append(np.array([pts[-1][0], foot, zd]))
    p.always(tube(pts, r, seg(14, 6), bend=[.075] + [.06] * 12), None, 40); entry(p, np.array([s * .436, 3.535, zd]), np.array([s, 0, 0.]), r); entry(p, pts[-1], np.array([0, 1., 0]), r)
    up = lambda a: np.array([math.sin(math.radians(a)) * -s, math.cos(math.radians(a)), 0]); flanges(p, round_(8), up(8), r)
    for a in (30, -13):
        q, d = round_(a), up(a); o = np.array([s * math.cos(math.radians(a)), math.sin(math.radians(a)), 0]); p.add(tube([q - d * .014, q + d * .014], r + .004, seg(14)), None, 40, only=1); p.add(box(.026, .026, .030, .002), frame(q - o * (r + .006), o), 30)
    return p
def lagged():
    """Lagged feed pipe along the right-hand side, from the pump up to the clack valve's level."""
    p = Part(); f = lambda y, z: np.array([side(y, z, .046), y, z]); p.add(tube([np.array([side(2.36, 3.02, .045), 2.36, 3.02]), f(2.36, 2.0), f(2.36, .95), f(2.36, .28), np.array([side(2.36, -.4, .046), 2.36, .05]), f(2.36, -.7), f(2.36, -1.38), f(2.36, -1.38) * [1, 0, 1] + [0, 2.19, 0]], .034, seg(14), bend=[.10] * 5 + [.075]), None, 40, only=1); entry(p, f(2.36, -1.38) * [1, 0, 1] + [0, 2.215, 0], np.array([0, 1., 0]), .034)
    for z in (2.7, 2.1, 1.5, .9, -.5, -1.1): strap(p, f(2.36, z), .034, 1)
    return p


def lubricators():
    """Mechanical lubricators on the running plate, each feeding a fan of small pipes."""
    p = Part()
    for s, z in ((-1, 1.62), (1, 1.62)):
        x = s * 1.12; y = 2.222; p.add(block(x - .070, x + .070, y, y + .135, z - .125, z + .125, .010), None, 30, only=1); p.add(block(x - .078, x + .078, y + .135, y + .150, z - .133, z + .133, .005), None, 30, only=1); p.add(block(x - .088, x + .088, y - .012, y + .006, z - .150, z + .150, .003), None, 30)
        p.add(lathe([(.020, 0), (.020, .020), (.026, .022), (.026, .034), (0, .036)], 12), frame((x, y + .150, z + .07), (0, 1, 0)), 35); p.add(lathe([(.030, 0), (.030, .020), (.012, .022), (.012, .045), (0, .046)], 14), frame((x + s * .070, y + .07, z), (s, 0, 0)), 35); p.add(plate(capsule(.016, .010, .11), .008, .001), frame((x + s * .108, y + .07, z), (s, 0, 0), (0, -.8, -.6)), 30)
        for i in range(6):
            zz = z - .095 + .038 * i; p.add(nut(.016, .014), frame((x - s * .070, y + .10, zz), (-s, 0, 0)), 25); X = side(y + .02, z); pts = [(x - s * .080, y + .10, zz), (s * (X + .055), y + .10 + .004 * i, zz), (s * (side(y + .16 + .012 * i, z + .3) + .012), y + .16 + .012 * i, z + .28 + .02 * i), (s * (side(y + .16 + .012 * i, 2.35) + .012), y + .16 + .012 * i, 2.35), (s * (side(y + .16 + .012 * i, 3.45 + .03 * i) + .012), y + .16 + .012 * i, 3.45 + .03 * i), (s * (side(y - .02, 3.50 + .03 * i) + .012), y - .02, 3.50 + .03 * i)]; p.add(tube(pts, .0045, 5, bend=.03), None, 50, ('spot', (s * side(y + .19, 2.95), y + .19, 2.95), 'under'))
        for zz in (2.1, 2.75, 3.3): M = np.array([s * side(y + .19, zz, .010), y + .19, zz]); p.add(block(M[0] - .008, M[0] + .008, y + .150, y + .232, zz - .008, zz + .008, .002), None, 30)
    return p


def pump_pipes():
    """From the top of each pump round and into the side of the firebox."""
    p = Part()
    for s, z, y0, y in ((-1, -1.15, 1.83, 1.950), (-1, -1.47, 1.81, 1.925), (1, -1.30, 1.745, 1.950)):
        x = side(y, z); d = np.array([s, 0, 0.]); p.add(tube([(s * 1.11, y0, z), (s * 1.11, y, z), (s * (x - .03), y, z)], .0135, seg(12, 6), bend=.05), None, 40, only=1); p.add(lathe([(.033, 0), (.033, .013), (.019, .016), (.019, .026)], seg(16, 8)), frame((s * 1.11, y0, z), (0, 1, 0)), 32, only=1); p.add(nut(.036, .018), frame((s * 1.02, y, z), d), 25); entry(p, np.array([s * x, y, z]), d, .0135)
    return p


def pumps():
    """Steam compressor and feed pump on the frame ahead of the trailing wheels: steam cylinder above, open middle, finned air cylinder below."""
    p = Part()
    for s, z, y1 in ((-1, -1.15, 1.840), (-1, -1.47, 1.820), (1, -1.30, 1.755)):
        M = np.array([[1, 0, 0, s * 1.11], [0, 0, 1, 0], [0, -1, 0, z], [0, 0, 0, 1.]]); n = seg(22, 10); r = .098 if s < 0 else .115; f = [(0, .800), (r * .7, .802), (r * .92, .815), (r * .92, .835)]
        y = .850
        while y < 1.30: f += [(r * .78, y), (r * 1.12, y + .005), (r * .78, y + .012)] if forge.Q == 0 else []; y += .042 if s < 0 else .064
        p.always(lathe(f + [(r * .78, 1.31), (r * 1.10, 1.315), (r * 1.10, 1.340), (r * .55, 1.345), (r * .55, 1.440), (r * 1.10, 1.445), (r * 1.10, 1.470), (r * .95, 1.475), (r * .95, y1 - .075), (r * 1.10, y1 - .070), (r * 1.10, y1 - .045), (r * .9, y1 - .040), (r * .7, y1 - .012), (0, y1)], n), M, 28); ringed(p, M @ xy(1.340), r * .95, 8, .016); ringed(p, M @ xy(y1 - .045), r * .97, 10, .016)
        p.add(tube([(s * (1.11 + r * 1.0), 1.52, z), (s * (1.11 + r * 1.35), 1.52, z), (s * (1.11 + r * 1.35), 1.28, z), (s * (1.11 + r * 1.0), 1.28, z)], .012, 8, bend=.02), None, 40); p.always(block(*sorted((s * .62, s * 1.04)), 1.50, 1.62, z - .035, z + .035, .005), None, 30); p.add(block(*sorted((s * .62, s * 1.04)), 1.425, 1.475, z - .030, z + .030, .005), None, 30)
        for a in range(4): t = math.pi / 4 + math.pi / 2 * a; p.add(tube([(s * 1.11 + r * .85 * math.cos(t), 1.34, z + r * .85 * math.sin(t)), (s * 1.11 + r * .85 * math.cos(t), 1.45, z + r * .85 * math.sin(t))], .009, 6), None, 40)
    return p


DOOR = .875, 5.87                                         # the door is part of a ball: its radius, and where its middle lies
LAMP = 3.270, 6.600                                       # the lamp's middle line, and the front of its glass (W13Parts.cs puts the light there)
def on_door(x, y, up=0.): q = np.array([x, y - CY, math.sqrt(DOOR[0] ** 2 - x * x - (y - CY) ** 2)]); return q * (1 + up / DOOR[0]) + [0, CY, DOOR[1]]
def lamp():
    """Headlamp where the drawing has it: a short round case high on the smokebox door. Its back edge and its bolted flange follow the curve of the door, so nothing hangs in the air."""
    p = Part(); y, z = LAMP; n = seg(40, 14); turn = [(math.cos(a), math.sin(a)) for a in np.arange(n) * 2 * math.pi / n]; foot = lambda r, up: [on_door(r * c, y + r * s, up) for c, s in turn]; face = lambda r, q: [np.array([r * c, y + r * s, q]) for c, s in turn]
    p.always(loft([foot(.130, -.004), foot(.130, .007), foot(.126, .010), foot(.086, .010), foot(.086, -.004)], loop=True), None, 32)
    p.always(loft([foot(.090, -.012), face(.090, z - .052), face(.098, z - .048), face(.101, z - .043), face(.101, z - .002), face(.098, z + .003), face(.084, z + .003), face(.081, z - .010), face(.030, z - .012)], cap1=True), None, 32)
    for i in range(6): a = math.pi / 3 * (i + .5); q = on_door(.111 * math.cos(a), y + .111 * math.sin(a), .009); p.add(nut(.017, .009), frame(q, q - [0, CY, DOOR[1]]), 25)
    p.add(tube([(-.026, y + .106, z - .046), (.026, y + .106, z - .046)], .008, 10), None, 40); p.add(block(-.012, .012, y + .086, y + .110, z - .080, z - .040, .003), None, 30); p.add(block(-.010, .010, y - .116, y - .094, z - .050, z - .006, .003), None, 30)          # hinge above, catch below
    return p
def lens(): z = LAMP[1]; p = Part(); p.always(lathe([(.0815, z - .009), (.070, z - .004), (.045, z), (.020, z + .002), (0, z + .0025)], seg(32, 12)), np.array([[1, 0, 0, 0], [0, 1, 0, LAMP[0]], [0, 0, 1, 0], [0, 0, 0, 1.]]), 60); return p


ALL = ((-9, -9, -9), (9, 9, 9))
def edits():
    root = 'PROTO5AT_template/Model/5AT/engine/'                                                               # pipes and fittings belong to the boiler's own mesh and wear its paint, whichever paint or skin that is
    fixed = {root + 'boiler': ([((0, 1.39, -2.71), (.99, 3.61, 6.49)), ((0, 1.63, .5), (.99, 3.61, 3.78)), ((0, 1.88, 6.48), (.74, 3.35, 6.80)), ((.89, 2.95, -1.49), (.93, 3.03, -.53))], {0: Part().join(shell(), bands(), backhead(), clacks(), steam_pipe(), lagged(), lubricators(), pump_pipes())}, [((-1, 1.60, 3.71), (1, 3.60, 3.77)), ((-1, 1.60, 2.61), (1, 3.60, 2.67)), ((-1, 1.60, 1.41), (1, 3.60, 1.47)), ((-1, 1.60, .51), (1, 3.62, .57)), ((-.93, 2.94, -1.49), (.93, 3.04, -.52))]),
             root + 'boiler_fittings': ([ALL], {0: Part().join(dome(), rails(), valves())}), root + 'chimney': ([ALL], {0: chimney()}), root + 'compressor_feedpump': ([ALL], {0: pumps()}), root + 'front_lamps': ([((0, 3.14, 6.6), (.10, 3.28, 6.72))], {0: lamp()}),
             'PROTO5AT_template/Artwork106 heater casings LOD*': ([ALL], {0: heaters()}), 'PROTO5AT_template/Artwork106 heater hardware LOD*': ([((.10, 3.05, 2.15), (.75, 3.60, 2.25)), ((.10, 3.05, 3.74), (.75, 3.62, 4.06)), ((.54, 3.20, -1.55), (.92, 3.28, 3.95)), ((.85, 1.735, -1.52), (1.145, 2.06, -.885)), ((.98, 1.70, -1.60), (1.24, 1.86, -1.00)), ((.67, 3.00, 3.76), (.77, 3.18, 3.84))], {})}
    return fixed, {'Smokebox lens': ('glass', lens(), 'mesh')}
