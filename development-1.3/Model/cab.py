"""Cab interior: pipework, burner front, floor boards, framing, seats, arm rests, tools and wiring. Nothing here has a collider and nothing stands in front of a control, gauge or label (sight.py checks that from three eye positions).
Engine axes. The backhead is the plane z = -2.73; the driver stands on the left (x negative)."""
from forge import *; import forge
from frame import block, bolt, ringed, xy, yz
AROUND = ['PROTO5AT_template/Model/5AT/engine/cab_shell']; T = {}
PANE = rounded([(-2.655, 2.481), (-2.198, 2.481), (-2.522, 3.146), (-2.655, 3.146)], .050, 5)                             # (z, y): the slanted pane ahead of each side window, as high as that window, its front edge parallel to the cab front
SEAL = .4938, .8837                                                                                                      # the black of the 1.2 window seals on the cab sheet
OPENINGS = [('PROTO5AT_template/Model/5AT/engine/cab_shell', PANE, 1.270, 1.305)]
def prepare(m):
    v, t = [], []; base = 0
    for i in m.find(AROUND[0] + '/', 0):
        if m.nodes[i]['render']: q = m.placed(i); v.append(q); t.append(m.mesh(i).tris + base); base += len(q)
    T['shell'] = tree(np.concatenate(v), np.concatenate(t))
def roof(x, z): h = T['shell'].ray_cast(Vector((x, 3.25, z)), Vector((0, 1, 0)), 1.); return 3.25 + (h[3] if h[3] is not None else .4)
def wall(s, y, z): h = T['shell'].ray_cast(Vector((s * 1.10, y, z)), Vector((s, 0, 0)), .4); return s * (1.10 + (h[3] if h[3] is not None else .16))
Z = -2.742                                                                                                          # pipes lie just off the backhead
def pipe(p, pts, r, bend=.03, only=1): p.add(tube(pts, r, seg(9, 5), bend=bend), None, 45, only=only)
def union(p, x, y, z, d, af=.026): p.add(nut(af, .016), frame(np.array([x, y, z]) - unit(d) * .008, d), 25)
def clip(p, x, y, r, across=True): p.add(block(x - (.004 if across else r + .010), x + (.004 if across else r + .010), y - (r + .010 if across else .004), y + (r + .010 if across else .004), -2.7315 - 2 * r - .010, -2.7295, .001), None, 30)


def backhead_pipes():
    c, b, s = Part(), Part(), Part()
    # turret to blower and feed pump, then down to the floor
    pipe(c, [(.40, 3.425, -2.775), (.535, 3.425, -2.775), (.550, 3.40, Z), (.550, 3.19, Z), (.545, 3.080, Z), (.505, 3.080, Z)], .010); pipe(c, [(.40, 3.400, -2.790), (.565, 3.400, -2.790), (.590, 3.37, Z), (.590, 2.86, Z), (.605, 2.790, Z), (.650, 2.790, Z), (.650, 2.750, Z)], .010)
    pipe(c, [(.470, 3.045, Z), (.470, 2.98, Z), (.488, 2.93, Z), (.488, 1.43, Z)], .010); pipe(c, [(.650, 2.685, Z), (.650, 2.50, Z), (.685, 2.44, Z), (.685, 1.93, Z)], .012)
    # gauge pipes, gathered into bundles at both edges of the backhead
    pipe(c, [(-.650, 2.985, Z), (-.650, 2.955, Z), (-.790, 2.955, Z), (-.790, 1.93, Z)], .005, .02, 0); pipe(c, [(-.650, 2.620, Z), (-.650, 2.590, Z), (-.806, 2.590, Z), (-.806, 1.93, Z)], .005, .02, 0); pipe(c, [(-.650, 2.360, Z), (-.650, 2.325, Z), (-.822, 2.325, Z), (-.822, 1.93, Z)], .005, .02, 0)
    pipe(c, [(.700, 3.125, Z), (.700, 3.095, Z), (.816, 3.095, Z), (.816, 1.93, Z)], .005, .02, 0); pipe(c, [(-.030, 2.775, Z), (-.030, 2.470, Z), (-.095, 2.400, Z), (-.140, 2.385, Z)], .005, .02, 0)
    # atomising steam and oil to the burner
    pipe(c, [(.193, 3.40, -2.775), (.193, 3.36, Z), (.193, 2.95, Z), (.232, 2.88, Z), (.232, 2.44, Z), (.205, 2.410, Z), (.172, 2.410, Z)], .008); pipe(s, [(-.248, 1.43, Z), (-.248, 2.34, Z), (-.225, 2.362, Z), (-.200, 2.362, Z)], .011)
    pipe(c, [(.170, 2.275, Z), (.170, 2.215, Z), (.140, 2.165, Z), (.140, 1.86, Z), (.142, 1.78, Z), (.110, 1.655, -2.775)], .009); pipe(s, [(-.170, 2.275, Z), (-.170, 2.215, Z), (-.140, 2.165, Z), (-.140, 1.86, Z), (-.142, 1.78, Z), (-.110, 1.655, -2.775)], .011)
    # three brake pipes rising beside the pedestal
    for i in range(3): z = -3.00 - .045 * i; pipe(c if i else s, [(-.200, 1.41, z), (-.200, 1.96 - .06 * i, z), (-.222, 1.985 - .06 * i, z)], .008, .02, 0); union(b, -.204, 1.952 - .06 * i, z, (0, 1, 0), .022); union(b, -.200, 1.425, z, (0, 1, 0), .024)
    for x, y, d in ((.550, 3.30, 1), (.520, 3.080, 0), (.590, 2.95, 1), (.488, 2.86, 1), (.488, 1.46, 1), (.685, 2.35, 1), (.650, 2.655, 1), (.232, 2.50, 1), (.170, 2.255, 1), (-.170, 2.255, 1), (-.248, 2.28, 1), (-.248, 1.46, 1)): union(b, x, y, Z, (0, 1, 0) if d else (1, 0, 0))
    for x, y in ((-.790, 2.92), (-.806, 2.555), (-.822, 2.29), (.816, 3.06), (-.030, 2.74)): union(b, x, y, Z, (0, 1, 0), .015)
    for y in (2.10,): clip(s, -.806, y, .024)
    for x, ys, r in ((.488, (2.62, 2.30, 1.85), .010), (.685, (2.28,), .012), (.816, (2.75, 2.35), .005), (.550, (3.24,), .010), (.590, (3.02,), .010), (.232, (2.62,), .008), (-.248, (2.00, 1.65), .011), (.140, (2.05,), .009), (-.140, (2.05,), .011)):
        for y in ys: clip(s, x, y, r)
    return c, b, s


def burner():
    """Front plate of the oil burner under the sight glass: air register, oil and steam elbows, clamp bolts."""
    i, b, s = Part(), Part(), Part(); M = frame((0, 1.600, -2.7295), (0, 0, -1), (1, 0, 0)); n = seg(48, 16)
    i.add(lathe([(.158, 0), (.158, .012), (.152, .018), (.128, .018), (.124, .014), (.118, .014), (.116, .050), (.108, .058), (.070, .058), (.064, .064), (.064, .088), (.058, .094), (0, .094)], n), M, 28, only=1); ringed(b, M @ xy(.018), .140, 12, .020)
    for k in range(16): a = 2 * math.pi * k / 16; i.add(box(.004, .022, .028, .001), M @ np.array([[math.cos(a), -math.sin(a), 0, .1185 * math.cos(a)], [math.sin(a), math.cos(a), 0, .1185 * math.sin(a)], [0, 0, 1, .032], [0, 0, 0, 1.]]) @ np.diag([2.2, 1, 1, 1.]), 30)
    s.add(tube([(.085, 1.690, -2.768), (.135, 1.730, -2.790)], .006, 8), None, 40); s.add(ball(.013, 12), frame((.139, 1.733, -2.792), (0, 0, 1)), 60)                                                        # handle of the register
    for q in (-1, 1): b.add(lathe([(.020, 0), (.020, .020), (.015, .024), (.015, .044), (.019, .046), (.019, .060), (0, .062)], 14), frame((q * .058, 1.632, -2.788), (q * .8, .45, -.05)), 32); b.add(nut(.034, .016), frame((q * .098, 1.655, -2.790), (q * .8, .45, -.05)), 25)
    ringed(b, M @ xy(.094), .040, 6, .012); b.add(nut(.026, .012), M @ xy(.094), 25); return i, b, s


def floor():
    """Boards laid lengthwise between the splashers and across the back, screwed down."""
    w, s = Part(), Part(); y = 1.4025; t = .012
    def board(x0, x1, z0, z1): w.add(plate(rect(x1 - x0, z1 - z0), t, .002), np.array([[1, 0, 0, (x0 + x1) / 2], [0, 0, 1, y - .001], [0, -1, 0, (z0 + z1) / 2], [0, 0, 0, 1.]]), 25)
    k = 8
    for i in range(k):
        x0, x1 = -.600 + 1.2 * i / k + .002, -.600 + 1.2 * (i + 1) / k - .002; cut = [-4.30, -3.62, -2.765] if i % 2 else [-4.30, -3.30, -2.765]
        if x0 < -.21: cut = [-4.30, -2.765]                                                                          # clear of the brake pedestal, the sander pedal and its label
        for a, b in zip(cut[:-1], cut[1:]):
            if x0 < -.21 and b > -3.0:
                board(x0, x1, a + .002, -3.515)                                                                      # stop at the brake pedestal
            else: board(x0, x1, a + .002, b - .002)
            for z in (a + .05, b - .05):
                if not (x0 < -.21 and z > -3.52): s.add(lathe([(.005, 0), (.004, .0008), (0, .0008)], 8), frame(((x0 + x1) / 2, y + t - .001, z), (0, 1, 0)), 40)
    for q in (-1, 1):
        for i in range(4): x0, x1 = .604 + .1575 * i + .002, .604 + .1575 * (i + 1) - .002; board(*sorted((q * x0, q * x1)), -4.298, -3.535)
    s.add(block(-.604, .604, y - .001, y + t + .003, -2.763, -2.748, .001), None, 30); s.add(block(-1.24, 1.24, y - .001, y + t + .002, -4.306, -4.299, .001), None, 30); k = Part(); k.add(plate(rect(2.44, .655), .0035), np.array([[1, 0, 0, 0], [0, 0, 1, y - .001], [0, -1, 0, -4.634], [0, 0, 0, 1.]]), 25)
    for x in np.linspace(-1.18, 1.18, 9):
        for z in (-4.33, -4.94): s.add(rivet(.016, .003, 8), frame((x, y + .002, z), (0, 1, 0)), 60)
    return w, s, k


def framing():
    """Painted steel: roof hoops, waist rails, skirting, corner posts and rows of rivets. Skins colour it with the cab."""
    p = Part(); side = lambda d: 1 if d >= 0 else -1                                                               # paint: the thin flanges unfold onto the wall or roof right beside them, so every skin's colours and lines run straight on over them
    def hoop(z): return 'like', lambda q: (q[0], roof(q[0], z), z + side(q[2] - z) * (abs(q[2] - z) + roof(q[0], z) - q[1]))
    def post(x, z): return 'like', lambda q: (x, q[1], z + side(q[2] - z) * (abs(q[2] - z) + abs(q[0] - x)))
    def rail(x, y): return 'like', lambda q: (x, y + side(q[1] - y) * (abs(q[1] - y) + abs(q[0] - x)), q[2])
    for z in (-4.80, -4.22, -3.05, -2.52):
        xs = np.linspace(-1.20, 1.20, seg(22, 8)); up = [np.array([x, roof(x, z), z]) for x in xs]; rows = [[q + [0, .004, -.022], q + [0, -.022, -.022], q + [0, -.022, -.018], q + [0, -.004, -.018], q + [0, -.004, .022], q + [0, .004, .022]] for q in up]; p.add(loft(rows, True, True), None, 30, hoop(z), only=1)
        for x in np.linspace(-1.10, 1.10, 12): p.add(rivet(.014, .005, 6), frame((x, roof(x, z) - .004, z + .006), (0, -1, 0)), 60)
    for s in (-1, 1):
        x = wall(s, 2.0, -3.4); X = lambda a, b: sorted((x - s * a, x - s * b))
        p.add(block(*X(-.002, .010), 1.402, 1.470, -4.09, -1.98, .002), None, 25, rail(x, 1.436))                                  # skirting
        for z in (-4.085, -2.702): p.add(block(*X(-.002, .012), 1.47, 3.50, z - .020, z + .020, .002), None, 25, post(x, z), only=1);          # the forward post stands between the two windows
        [p.add(rivet(.014, .005, 6), frame((x - s * .012, y, z), (-s, 0, 0)), 60) for y in np.linspace(1.55, 3.42, 14)]
        p.add(block(*X(-.002, .010), 2.385, 2.415, -4.065, -2.08, .002) if s > 0 else block(*X(-.002, .010), 2.405, 2.430, -3.59, -2.08, .002), None, 25, rail(x, 2.400 if s > 0 else 2.4175)); p.add(block(*X(-.002, .010), 3.205, 3.235, -4.065, -2.46, .002), None, 25, rail(x, 3.220))
        for z in np.linspace(-3.98 if s > 0 else -3.52, -2.72, 9 if s > 0 else 6): p.add(rivet(.012, .004, 6), frame((x - s * .010, 2.400 if s > 0 else 2.4175, z), (-s, 0, 0)), 60)
        for z in np.linspace(-3.98, -2.72, 9): p.add(rivet(.012, .004, 6), frame((x - s * .010, 3.220, z), (-s, 0, 0)), 60)
    x, z = -1.150, -4.910; y = roof(x, z); p.add(tube([(x, 3.50, z), (x, y + .004, z)], .0145, 10), None, 40, ('uv', SEAL)); p.add(lathe([(.030, 0), (.030, .006), (.018, .010)], 12), frame((x, y - .002, z), (0, -1, 0)), 30, ('uv', SEAL))      # the cabinet's conduit reaches the roof
    for x in (-.52, .52): p.add(block(x - .016, x + .016, 1.41, 3.50, -4.978, -4.966, .002), None, 25); [p.add(rivet(.014, .005, 6), frame((x, y, -4.966), (0, 0, 1)), 60) for y in np.linspace(1.5, 3.42, 14)]
    for s in (-1, 1):                                                                                               # beading and rivets along the splashers
        pts = [np.array([s * .628, 1.36 + .625 * math.sin(a), 0]) for a in np.linspace(.35, 1.6, 9)]
    return p


DOOR_BARS = -4.870, -4.040                                                                                               # one bar on each side of each cab door, as drawn
def panes():
    """The drawing carries the side window's glass forward along the slope of the cab front; 1.2 had bare plate there. -> frame, glass"""
    f, g = Part(), Part(); hole = rounded([(-2.655, 2.481), (-2.198, 2.481), (-2.522, 3.146), (-2.655, 3.146)], .050, 5)
    for s in (-1, 1):
        at = lambda x: np.array([[0, 0, s, s * x], [0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1.]])
        f.always(plate(inset(hole, -.015), .0645, .003, holes=[inset(hole, .014)]), at(1.254), 30, ('uv', SEAL)); g.always(plate(inset(hole, .008), .006), at(1.285), 25)
    return f, g


def door_rails():
    """Outside: a round rail in the place of each square bar of 1.2, held by a turned pillar at both ends."""
    p = Part()
    for s in (-1, 1):
        for z in DOOR_BARS:
            x = s * 1.352; p.always(tube([(x, 1.262, z), (x, 2.402, z)], .0145, seg(12, 6)), None, 40)
            for y in (1.285, 2.379): p.always(lathe([(.027, -.002), (.027, .005), (.017, .010), (.0115, .020), (.0115, .034), (.018, .042)], seg(14, 6)), frame((s * 1.300, y, z), (s, 0, 0)), 35); p.always(ball(.0235, seg(14, 6)), frame((x, y, z), (0, 1, 0)), 60)
    return p


def seats():
    """Tip-up seats on the side walls. The driver's is down, close to the door; the fireman's is folded up against the handbrake pillar. No collider on either. Arm rests on both sills."""
    l, s, w = Part(), Part(), Part()
    for q, z, down in ((-1, -3.885, True), (1, -3.500, False)):
        x = wall(q, 2.0, z); d = -q; F = lambda a, b: sorted((x + d * a, x + d * b)); pad = plate(rounded(rect(.36, .33), .050, 4), .055, .016); pan = plate(rounded(rect(.38, .35), .055, 4), .008, .001)
        for zz in (z - .13, z + .13): s.add(block(*F(-.002, .012), 1.70, 1.99, zz - .022, zz + .022, .003), None, 25); [bolt(s, x + d * .012, yy, zz, (d, 0, 0), .016) for yy in (1.725, 1.860)]
        s.add(tube([(x + d * .030, 1.975, z - .165), (x + d * .030, 1.975, z + .165)], .009, 10), None, 40)                         # hinge rod
        if down:
            at = lambda y: frame((x + d * .235, y, z), (0, 1, 0), (0, 0, 1)); l.add(pad, at(1.992), 40, only=1); s.add(pan, at(1.984), 30, only=1); l.add(lathe([(.006, 0), (.006, .004), (0, .007)], 8), at(2.047), 60)
            for zz in (z - .13, z + .13): s.add(tube([(x + d * .016, 1.745, zz), (x + d * .335, 1.975, zz)], .008, 8), None, 40); s.add(tube([(x + d * .030, 1.977, zz), (x + d * .400, 1.977, zz)], .008, 8), None, 40); s.add(ball(.013, 10), frame((x + d * .335, 1.975, zz), (0, 0, 1)), 60)
        else:
            at = lambda t: frame((x + d * t, 2.165, z), (d, 0, 0), (0, 1, 0)); l.add(pad, at(.040), 40, only=1); s.add(pan, at(.032), 30, only=1); l.add(lathe([(.006, 0), (.006, .004), (0, .007)], 8), at(.095), 60)
        for z0, z1 in ((-3.94, -3.50), (-3.36, -2.92)): l.add(plate(rounded(rect(z1 - z0, .060), .026, 4), .026, .010), frame((x + d * .034, 2.476, (z0 + z1) / 2), (0, 1, 0), (0, 0, 1)), 40, only=1)
    return l, s, w


def wiring():
    """Steel conduit from the switch panel and the lamp to the electrical cabinet, with saddles and junction boxes."""
    s, k = Part(), Part(); x = wall(-1, 2.0, -3.6) + .012; r = .009
    def run(pts, bend=.05): s.add(tube(pts, r, seg(9, 5), bend=bend), None, 45, only=1)
    run([(x, 2.255, -3.645), (x, 1.555, -3.645), (x, 1.500, -3.70), (x, 1.500, -4.05)]); k.add(block(x - .014, x + .034, 1.46, 1.54, -4.085, -4.035, .004), None, 30)
    y = lambda q, z: roof(q, z) - .014; run([(.0, y(0, -4.35), -4.37), (.0, y(0, -4.30), -4.30), (-.55, y(-.55, -4.30), -4.30), (-.95, y(-.95, -4.30), -4.30), (-1.05, y(-1.05, -4.42), -4.42), (-1.05, y(-1.05, -4.90), -4.945), (-1.05, 3.115, -4.945)]); run([(-.55, y(-.55, -4.30), -4.30), (-.60, y(-.60, -4.0), -4.05), (-.60, y(-.60, -3.2), -3.2), (-.60, y(-.60, -2.62), -2.62)])
    k.add(block(-.585, -.515, y(-.55, -4.30) - .022, y(-.55, -4.30) + .012, -4.335, -4.265, .004), None, 30)
    for q, z in ((-.25, -4.30), (-.80, -4.30), (-.60, -3.75), (-.60, -2.85)): k.add(block(q - .016, q + .016, y(q, z) - .011, y(q, z) + .014, z - .016, z + .016, .002), None, 30)
    for yy in (2.10, 1.75): k.add(block(x - .013, x + .012, yy - .010, yy + .010, -3.667, -3.623, .002), None, 30)
    return s, k


def tools():
    """Tool board under the cabinet, a small shelf with two oil cans, and the driver's document frame."""
    w, s, b, c, r = Part(), Part(), Part(), Part(), Part(); z = -4.9755
    w.add(plate(rounded(rect(.50, .40), .012, 2), .016, .003), frame((-.850, 2.170, z), (0, 0, 1), (1, 0, 0)), 30, only=1)
    for i, (L, a) in enumerate(((.30, .017), (.26, .015), (.22, .013), (.18, .011))):
        x = -1.040 + .085 * i; y = 2.335; jaw = lambda q, f: [(q + f * a * 1.7 * math.cos(t), a * 1.7 * math.sin(t)) for t in np.radians(np.arange(40, 321, 28))]
        s.add(plate(ccw([(0, -a * .45), (L, -a * .45), (L, a * .45), (0, a * .45)]), .007, .0015), frame((x, y, z + .022), (0, 0, 1), (0, -1, 0)), 30)
        for q, f in ((-a * .8, -1), (L + a * .8, 1)): s.add(plate([(q + a * 1.7 * math.cos(t), a * 1.7 * math.sin(t)) for t in ([math.radians(180 + 28 + (304 * k / 9)) for k in range(10)] if f < 0 else [math.radians(28 + (304 * k / 9)) for k in range(10)])], .010, .002, holes=[]), frame((x, y, z + .0205), (0, 0, 1), (0, -1, 0)), 30)
        b.add(lathe([(.004, 0), (.004, .026), (.007, .028), (0, .031)], 8), frame((x, y - .004, z + .012), (0, 0, 1)), 40)
    w.add(tube([(-.655, 2.300, z + .034), (-.655, 2.030, z + .034)], .011, 10), None, 40); s.add(block(-.715, -.600, 2.300, 2.335, z + .020, z + .050, .005), None, 30); b.add(tube([(-.70, 2.293, z + .012), (-.70, 2.293, z + .055)], .004, 6), None, 40); b.add(tube([(-.612, 2.293, z + .012), (-.612, 2.293, z + .055)], .004, 6), None, 40)       # hammer
    s.add(block(-1.09, -.62, 1.742, 1.750, z, z + .150, .001), None, 30); s.add(block(-1.09, -.62, 1.750, 1.772, z + .145, z + .150, .001), None, 30)
    for x in (-1.04, -.67): s.add(plate([(0, 0), (.13, 0), (0, -.11)], .006, .001), np.array([[0, 0, 1, x], [0, 1, 0, 1.742], [1, 0, 0, z], [0, 0, 0, 1.]]), 30)
    for x, k, q in ((-.96, 1., b), (-.80, .85, s)):
        M = frame((x, 1.750, z + .075), (0, 1, 0)); q.add(lathe([(.048 * k, 0), (.050 * k, .004), (.050 * k, .070 * k), (.040 * k, .086 * k), (.016 * k, .112 * k), (.012 * k, .120 * k), (.014 * k, .124 * k), (.014 * k, .134 * k), (0, .136 * k)], seg(20)), M, 32); q.add(tube([(x + .040 * k, 1.750 + .055 * k, z + .075), (x + .095 * k, 1.750 + .150 * k, z + .075), (x + .125 * k, 1.750 + .160 * k, z + .075)], .004 * k, 7, bend=.01, radii=None), None, 40); q.add(tube([(x - .048 * k, 1.750 + .020, z + .075), (x - .085 * k, 1.750 + .030 * k, z + .075), (x - .085 * k, 1.750 + .085 * k, z + .075), (x - .040 * k, 1.750 + .086 * k, z + .075)], .0035, 7, bend=.012), None, 40)
    x = wall(-1, 2.0, -2.80) + .006; b.add(plate(rect(.235, .315, .006), .006, .001, holes=[rect(.200, .280)]), frame((x + .004, 2.17, -2.80), (1, 0, 0), (0, 0, 1)), 30); c.add(plate(rect(.204, .284), .003), frame((x + .001, 2.17, -2.80), (1, 0, 0), (0, 0, 1)), 25)
    for i in range(11): r.add(block(x + .0038, x + .0046, 2.045 + .022 * i, 2.049 + .022 * i + (.008 if i == 10 else 0), -2.88 + (.03 if i == 10 else 0), -2.72 - (.03 * (i % 3) if i < 10 else .03), 0), None, 25)
    for z in (-2.845, -2.79): r.add(block(x + .0038, x + .0046, 2.04, 2.255, z - .0008, z + .0008, 0), None, 25)
    for q in (-1, 1): X = wall(q, 2.0, -3.4); s.add(tube([(X, 2.62, -4.875), (X - q * .050, 2.62, -4.875), (X - q * .050, 1.90, -4.875), (X, 1.90, -4.875)], .013, seg(10, 5), bend=.025), None, 40, only=1); [s.add(lathe([(.026, 0), (.026, .005), (.016, .007)], 12), frame((X, y, -4.875), (-q, 0, 0)), 30) for y in (2.62, 1.90)]                # grab rails by the doors
    return w, s, b, c, r


def edits():
    frames, glass = panes()
    pc, pb, ps = backhead_pipes(); bi, bb, bs = burner(); fw, fs, fk = floor(); sl, ss, sw = seats(); ws, wk = wiring(); tw, ts, tb, tc, tl = tools(); J = lambda *a: Part().join(*a)
    fixed = {'PROTO5AT_template/Model/5AT/engine/cab_shell': ([((1.295, 1.29, z - .025), (1.365, 2.46, z + .025)) for z in DOOR_BARS], {0: door_rails(), 1: framing().join(frames)}), 'PROTO5AT_template/5AT intact glass': ([], {2: glass})}
    new = {'Cab copper': ('copper', pc), 'Cab brass': ('brass', J(pb, bb, tb)), 'Cab steel': ('steel', J(ps, bs, fs, ss, ws, ts)), 'Cab iron': ('iron', J(bi, wk)), 'Cab wood': ('wood', J(fw, tw)), 'Cab leather': ('leather', sl), 'Cab card': ('cream', tc), 'Cab print': ('black', tl), 'Cab tread plate': ('tread', fk)}
    return fixed, new
