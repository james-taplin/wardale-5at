"""Fixed parts around the running gear: slidebars, motion and link brackets, cylinders, drain cocks, sandboxes and their pipes. Drawn in the engine's own axes on the right-hand side (x positive) and mirrored for the left."""
from forge import *; import forge
from gear import nut, ring_bolts
S = .0424; T = unit((0, S, 1)); U = unit((0, 1, -S))                                                                       # the cylinders slope 1 in 24
def axis(z, x=1.0, up=0): return np.array([x, 1.074 + S * (z - 3.167) + up, z])
def along(z, x=1.0, up=0): return frame(axis(z, x, up), T, (1, 0, 0))                                                  # local X outward, Y up, Z forward along the cylinder
def yz(x): return np.array([[0, 0, 1, x], [0, 1, 0, 0], [-1, 0, 0, 0], [0, 0, 0, 1.]]) @ np.diag([-1, 1, 1, 1.])        # an outline drawn as (z, y), thickness outward from x
def xy(z): return np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1.]])                                   # an outline drawn as (x, y), thickness forward from z
def block(x0, x1, y0, y1, z0, z1, c=.004): v, f = box(x1 - x0, y1 - y0, z1 - z0, c); return v + [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2], f
def bolt(p, x, y, z, d, af=.022, h=None, only=0): p.add(nut(af, h or af * .5), frame((x, y, z), d), 25, only=only)
def ringed(p, M, r, n, af, turn=0, only=0):
    for i in range(n): a = 2 * math.pi * (i + turn) / n; p.add(nut(af, af * .55), M @ np.array([[1, 0, 0, r * math.cos(a)], [0, 1, 0, r * math.sin(a)], [0, 0, 1, 0], [0, 0, 0, 1.]]), 25, only=only)


def slidebars():
    """Alligator bars: one above and one below, deepest where the crosshead presses hardest, bolted to the cylinder and to the motion bracket."""
    p = Part(); base = along(3.167); G = base @ np.array([[0, 0, 1, .958 - 1.0], [0, 1, 0, 0], [-1, 0, 0, 0], [0, 0, 0, 1.]]) @ np.diag([-1, 1, 1, 1.])                                    # drawn as (along, up)
    for s in (1, -1):
        end = .915 if s > 0 else .905; h = lambda a, b: (a, s * b); p.always(plate([h(-.70, .167), h(end, .167), h(end, .205), h(.72, .212), h(.30, .238), h(-.10, .246), h(-.42, .232), h(-.62, .206), h(-.70, .206)], .090, .004), G, 25)
        for a in (.86, .80): bolt(p, *(base @ np.array([0, s * .208, a, 1]))[:3], s * U, .026)
        for a in (-.10, .25): p.add(lathe([(.016, 0), (.016, .012), (.011, .016), (.011, .030), (.007, .034), (0, .034)], 10), frame((base @ np.array([0, s * .240, a, 1]))[:3], s * U), 40)                           # oil cups
        p.add(nut(.030, .010), frame((base @ np.array([.0, s * .1665, .905, 1]))[:3], s * U), 25)
    return p


def motion_bracket():
    """A plate from the frame over the leading wheel, with a yoke outside the connecting rod that holds both slidebars. Everything stays 3 mm outside the cap of the leading crank pin (x .955)."""
    p = Part(); line = [(.565, 1.42), (.650, 1.42), (.655, 1.85), (.695, 1.915), (.905, 1.915), (.958, 1.865), (.958, 1.236), (1.046, 1.236), (1.047, .905), (1.040, .850), (.958, .850), (.958, .822), (1.055, .822), (1.069, .840), (1.069, 1.80), (1.069, 2.13), (.86, 2.05), (.70, 1.985), (.565, 1.90)]
    p.always(plate(line, .026, .003, holes=[circle(.030, seg(16, 6), 1.006, 1.42), circle(.030, seg(16, 6), 1.006, 1.58), circle(.030, seg(16, 6), 1.006, 1.74), circle(.034, seg(16, 6), .80, 1.965)]), xy(2.487), 25)
    p.always(plate([(.650, 1.44), (.655, 1.85), (.695, 1.915), (.905, 1.915), (.958, 1.865), (.958, 1.236), (.967, 1.236), (.967, 1.870), (.909, 1.926), (.690, 1.926), (.644, 1.855), (.640, 1.44)], .084, .002), xy(2.458), 25)                             # flange round the inside
    p.always(block(1.060, 1.070, 1.236, 2.10, 2.458, 2.542), None, 25); p.always(block(.958, 1.064, 1.234, 1.262, 2.455, 2.545), None, 25); p.always(block(.958, 1.064, .806, .852, 2.455, 2.545), None, 25)
    for z in (2.475, 2.525):
        for x in (.985, 1.03): bolt(p, x, 1.262, z, (0, 1, 0), .022); bolt(p, x, .806, z, (0, -1, 0), .022)
    for y in (1.46, 1.54, 1.62, 1.70): bolt(p, .640, y, 2.50, (1, 0, 0), .024)
    return p


def link_bracket():
    """Carries the trunnions of the expansion link between two bolted plates."""
    p = Part(); line = [(1.262, 1.468), (1.52, 1.462)] + arc(1.590, 1.552, .100, 235, 415, seg(16, 6))[0:] + [(1.52, 1.642), (1.262, 1.662)]; hole = [circle(.022, seg(12, 6), 1.33, 1.565), circle(.026, seg(12, 6), 1.405, 1.560)]
    for x0, x1, o in ((1.026, 1.041, -1), (1.1995, 1.2135, 1)):
        p.always(plate(line, x1 - x0, .002, holes=hole), yz(x0), 28); X = x1 if o > 0 else x0; M = frame((X, 1.552, 1.590), (o, 0, 0)); p.always(lathe([(.062, 0), (.062, .008), (.056, .012), (.030, .012), (.026, .008), (0, .008)], seg(24, 8)), M, 30); ringed(p, M @ xy(.012), .046, 6, .013)
    beam = [(.597, 1.40), (.597, 1.70), (.70, 1.672), (1.2135, 1.664), (1.2135, 1.540), (.80, 1.532), (.66, 1.45)]; p.always(plate(beam, .022, .002, holes=[circle(.030, seg(14, 6), .74, 1.60), circle(.030, seg(14, 6), .85, 1.60), circle(.030, seg(14, 6), .95, 1.60)]), xy(1.262), 25)
    p.always(plate([(.597, 1.70), (.70, 1.672), (1.2135, 1.664), (1.2135, 1.654), (.70, 1.662), (.597, 1.690)], .090, .002), xy(1.232), 25); p.always(plate([(.660, 1.45), (.80, 1.532), (1.2135, 1.540), (1.2135, 1.550), (.796, 1.542), (.652, 1.458)], .090, .002), xy(1.232), 25)
    p.always(block(.595, .609, 1.38, 1.71, 1.215, 1.340), None, 25)
    for y in (1.41, 1.48, 1.55, 1.62, 1.68):
        for z in (1.232, 1.322): bolt(p, .609, y, z, (1, 0, 0), .022)
    for x in (1.075, 1.12, 1.165): bolt(p, x, 1.60, 1.284, (0, 0, 1), .022)
    return p


def cylinder():
    p = Part(); C = along(4.0); n = seg(56, 16)
    body = [(.046, -.045), (.082, -.045), (.082, -.030), (.066, -.026), (.066, .040), (.112, .044), (.112, .062), (.150, .070), (.205, .070), (.215, .078), (.246, .080), (.246, .108), (.238, .112), (.238, .124), (.254, .128)]                    # stuffing box, cover, flange
    p.always(lathe([(0, -.045)] + body + [(.254, 1.42), (.238, 1.424), (.238, 1.438), (.246, 1.442), (.246, 1.470), (.215, 1.472), (.200, 1.500), (.150, 1.535), (.080, 1.552), (.080, 1.700), (.070, 1.712), (0, 1.712)], n), C, 28)
    ringed(p, C @ xy(.080) @ np.diag([1, -1, -1, 1.]), .230, 18, .024); ringed(p, C @ xy(1.470), .230, 18, .024); ringed(p, C @ xy(.044) @ np.diag([1, -1, -1, 1.]), .097, 6, .020)
    for z in (.30, .69, 1.08): p.always(lathe([(.253, -.028), (.2585, -.026), (.2585, .026), (.253, .028)], n), C @ xy(z), 40); p.add(block(-.030, .030, .252, .270, -.022, .022, .003), C @ xy(z) @ frame((0, 0, 0), (0, 0, 1), (.8, -.6, 0)), 30)
    V = along(4.0, 1.07, .348); m = seg(44, 12); p.always(lathe([(0, .085), (.030, .085), (.046, .088), (.046, .128), (.080, .134), (.118, .136), (.142, .138), (.142, .164), (.134, .168), (.134, .178), (.150, .182), (.150, 1.150), (.134, 1.154), (.134, 1.164), (.142, 1.168), (.142, 1.194), (.110, 1.198), (.040, 1.205), (.040, 1.250), (0, 1.256)], m), V, 28)
    ringed(p, V @ xy(.138) @ np.diag([1, -1, -1, 1.]), .128, 12, .018); ringed(p, V @ xy(1.194), .128, 12, .018)
    for z in (.42, .92): p.always(lathe([(.149, -.022), (.1535, -.020), (.1535, .020), (.149, .022)], m), V @ xy(z), 40)
    p.always(plate([(.90, 1.28), (1.0, 1.36), (1.05, 1.60), (.90, 1.66), (.60, 1.66), (.60, 1.05), (.78, 1.05)], .82, .01), xy(4.22), 25)                                    # the casting between them and out to the frame
    for y in (1.12, 1.24, 1.36, 1.48, 1.60):
        for z in (4.215, 5.045): p.add(nut(.026, .012), frame((.640, y, z), (0, 0, -1 if z < 4.5 else 1)), 25)
    return p


def drains():
    """Three drain cocks under each cylinder, worked by one rod."""
    p = Part(); a, b = axis(4.10), axis(5.42); p.add(tube([(1.047, a[1] - .292, 4.10), (1.047, b[1] - .292, 5.42)], .008, 8), None, 40, only=1)
    for z in (4.17, 4.77, 5.36): q = axis(z); y = q[1] - .252; p.add(lathe([(.026, .010), (.026, -.012), (.017, -.014), (.017, -.052), (.022, -.054), (.022, -.074), (.013, -.078), (0, -.078)], seg(14)), frame((1.0, y, z), (0, 1, 0)), 35, only=1); p.add(tube([(1.0, y - .062, z), (1.03, y - .062, z), (1.045, y - .040, z)], .005, 6), None, 40)
    return p


def sanding():
    """Sandboxes under the running plate as drawn: one ahead of each coupled wheel and one behind the driving wheel, the corner next to the wheel cut away. A pipe leads from each, between frame and wheel and clear of the brake hangers, to the rail."""
    p = Part()
    for zc, d in ((2.134, 1), (0., 1), (0., -1), (-2.578, 1)):
        Z = lambda a: zc + d * a; line = [(Z(a), y) for a, y in ((.53, 2.19), (.53, 1.84), (.71, 1.66), (.93, 1.66), (.93, 2.19))]; p.always(plate(line if d > 0 else line[::-1], .300, .006), yz(.760), 25)
        p.always(plate([(Z(a), y) for a, y in ((.515, 2.020), (.945, 2.020), (.945, 2.045), (.515, 2.045))][::d], .330, .002), yz(.745), 25)                      # angle that carries it
        lid = frame((1.060, 1.835, Z(.80)), (1, 0, 0)); p.add(lathe([(.062, 0), (.062, .008), (.056, .012), (.016, .012), (.014, .024), (0, .024)], seg(20, 8)), lid, 30); ringed(p, lid @ xy(.010), .048, 6, .012)                                  # hand hole
        for a, y in ((.58, 1.93), (.88, 1.93), (.75, 1.70), (.88, 1.70)): p.add(rivet(.016, .005, 8), frame((1.060, y, Z(a)), (1, 0, 0)), 60)
        p.add(lathe([(.034, .004), (.034, -.010), (.026, -.014), (.026, -.050), (.020, -.056), (0, -.056)], seg(14, 6)), frame((.840, 1.660, Z(.86)), (0, 1, 0)), 35, only=1)                                                                              # the trap
        p.add(tube([(.840, 1.640, Z(.86)), (.840, 1.565, Z(.86)), (.650, 1.500, Z(.915)), (.622, 1.400, Z(.915)), (.622, .620, Z(.915)), (.640, .420, Z(.865)), (.725, .160, Z(.640)), (.752, .075, Z(.475))], .015, seg(10, 6), bend=.12), None, 40, only=1)
        p.add(lathe([(.022, 0), (.022, .055), (.016, .062), (.016, .070)], seg(12, 6)), frame((.737, .124, Z(.570)), (.027, -.085, -.165 * d)), 35, only=1); p.add(block(.595, .646, 1.010, 1.040, *sorted((Z(.895), Z(.935)))), None, 30, only=1); bolt(p, .646, 1.025, Z(.903), (1, 0, 0), .014)
    return p


def oil_pipes():
    """Lubrication pipes to the slidebars, cylinder and valve chest, clipped to the motion bracket."""
    p = Part(); r = .0055; a = axis(4.02); y = lambda z, up: axis(z)[1] + up
    for k, (x, ends) in enumerate(((1.02, [(1.02, y(3.42, .275), 3.42)]), (1.035, [(1.035, y(3.07, .276), 3.07)]))): q = ends[0]; p.add(tube([(1.055, 2.0, 2.448 - .012 * k), (1.055, 1.50 - .02 * k, 2.448 - .012 * k), (x, y(2.62, .30 + .02 * k), 2.60), (x, q[1] + .03, q[2] - .05), (x, q[1] - .03, q[2])], r, 6, bend=.04), None, 45)
    p.add(tube([(.70, 1.98, 4.10), (.80, 1.80, 4.08), (1.07, y(4.10, .56), 4.12), (1.07, y(4.42, .515), 4.42), (1.07, y(4.42, .49), 4.42)], r, 6, bend=.05), None, 45); p.add(tube([(.70, 1.96, 4.13), (.86, 1.76, 4.115), (1.215, y(4.10, .47), 4.13), (1.235, y(4.4, .14), 4.20), (1.248, y(4.4, .06), 4.36)], r, 6, bend=.05), None, 45); return p


def edits():
    """group -> (boxes whose old pieces go, {material slot: new Part}); a second result holds meshes in materials of their own."""
    drop = [((.940, .840, 2.58), (1.035, 1.325, 4.17)), ((1.02, 1.43, 1.31), (1.22, 1.66, 1.71)), ((.59, 1.55, 1.24), (1.22, 1.66, 1.35)), ((.715, .85, 4.07), (1.27, 1.43, 5.845)), ((.90, 1.32, 4.13), (1.235, 1.69, 5.21)), ((.59, 1.02, 4.19), (.705, 1.68, 5.125)), ((.69, 1.24, 2.46), (1.04, 2.21, 2.57)), ((.59, 1.55, 1.24), (.60, 1.66, 1.35)), ((.59, 1.02, 4.19), (.70, 1.68, 5.125))]
    a = lambda: Part().join(slidebars(), cylinder(), link_bracket(), drains(), oil_pipes()); b = lambda: Part().join(motion_bracket())
    fixed = {}
    for side in 'RL':
        f = (lambda p: p) if side == 'R' else (lambda p: p.mirrored()); fixed['PROTO5AT_template/Model/5AT/engine/chassis_' + side] = (drop, {0: f(a()), 1: f(b().join(sanding()))})
    return fixed, {}
