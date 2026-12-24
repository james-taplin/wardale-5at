"""Rods and valve gear for 1.3. The wheels are those of 1.2, unchanged: James prefers their larger holes and clear balance weights. Rod parts are drawn in their own animated frame: (X outward from the middle of the engine, Y along the part, Z across it), left side; the right side is the mirror image.
Sideways positions, outward from the centre line, chosen so that nothing passes through anything (checked by sweep.py):
  coupling rods .869-.940   connecting rod .957-1.043, now straight and in line with the piston rod   crosshead .930-1.084   lever 1.094-1.126 with jaws 1.076-1.144
  union link 1.130-1.150   link 1.050-1.163, its trunnions to 1.197 (the reversing arm passes at 1.169)   lifting link 1.171-1.193   eccentric rod 1.204-1.246"""
from forge import *; import forge
def flat(x0): return np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])                     # a plate in the Y-Z plane, thickness outward from x0
def pin(y, z, x0): M = flat(x0); M[1, 3], M[2, 3] = y, z; return M
def disc(p, y, z, x0, prof, n=None, **k): p.add(lathe([(r, x) for r, x in prof], n), pin(y, z, x0), **k)
def ring_bolts(p, y, z, x, r, n, af, h=None, turn=0, inward=False, only=0):
    for i in range(n):
        a = 2 * math.pi * (i + turn) / n; M = pin(y + r * math.cos(a), z + r * math.sin(a), x)
        if inward: M = M @ np.diag([1, 1, -1, 1])
        p.add(nut(af, h or af * .55), M, 25, only=only)
def cap(p, y, z, x, r, t, bolts=8, af=.017, n=None):
    """A roller bearing cover: turned plate, raised rim, bolts, and a small plug in the middle."""
    disc(p, y, z, x, [(r, 0), (r, t * .6), (r * .96, t * .75), (r * .60, t * .75), (r * .56, t), (0, t)], n or seg(32)); ring_bolts(p, y, z, x + t * .75, r * .79, bolts, af, af * .5); p.add(nut(.022, .008), pin(y, z, x + t), 25, only=0)


def at(x, y, z, M): q = np.eye(4); q[:3, 3] = x, y, z; return M @ q


# ---------- rods (left side)
def oilbox(p, y, z, x): p.add(box(.024, .070, .040, .004), np.array([[1, 0, 0, x], [0, 1, 0, y], [0, 0, 1, z], [0, 0, 0, 1.]]), 30)
def coupling_front():
    p = Part(); pk = [(sym([(.20, .040), (1.0, .036), (1.95, .038)]), .016)]; p.always(plate(capsule(.100, .100, 2.134, neck=[(.09, .060), (1.0, .055), (2.045, .058)]), .050, .004, pockets=pk, back=pk), flat(.875), 30)
    p.always(plate(capsule(.100, .072, .46, neck=[(.08, .058), (.40, .050)]), .022, .002), np.diag([1, -1, 1, 1.]) @ flat(.889), 30)                                                # the tongue behind the driving pin, for the knuckle
    disc(p, 0, 0, 0, [(.123, .869), (.127, .873), (.127, .946), (.122, .951), (0, .951)], seg(40, 12), only=9); disc(p, 2.134, 0, 0, [(.113, .869), (.117, .873), (.117, .924), (.112, .929), (0, .929)], seg(40, 12), only=9)
    cap(p, 2.134, 0, .929, .090, .012); ring_bolts(p, 0, 0, .951, .108, 10, .014, .004); disc(p, -.46, 0, 0, [(.030, .860), (.030, .938), (.022, .941), (0, .941)], seg(20)); return p
def coupling_rear():
    p = Part(); L = 2.578 - .46; S = np.array([[1, 0, 0, 0], [0, -1, 0, -.46], [0, 0, 1, 0], [0, 0, 0, 1.]]); pk = [(sym([(.34, .038), (1.2, .037), (L - .19, .038)]), .016)]
    body = ccw([(.15, -.053), (.30, -.056), (1.2, -.055), (L - .085, -.058)] + arc(L, 0, .100, -110, 110, seg(20, 6)) + [(L - .085, .058), (1.2, .055), (.30, .056), (.15, .053)]); p.always(plate(clean(body), .050, .004, pockets=pk, back=pk), S @ flat(.875), 30)
    for x in (.868, .913): p.always(plate(ccw(arc(0, 0, .070, 90, 270, seg(16, 6)) + [(.12, -.056), (.24, -.050), (.24, .050), (.12, .056)]), .019, .002), S @ flat(x), 30)                      # the fork that holds the tongue
    for y in (.17, .21): p.add(nut(.020, .008), S @ pin(y, 0, .932), 25)
    disc(p, -2.578, 0, 0, [(.113, .869), (.117, .873), (.117, .930), (.112, .935), (0, .935)], seg(40, 12), only=9); cap(p, -2.578, 0, .935, .090, .012); return p
def connecting():
    p = Part(); pk = [(sym([(.17, .032), (.35, .036), (1.6, .058), (2.93, .058)]), .017)]; p.always(plate(capsule(.080, .140, 3.195, neck=[(.07, .050), (.35, .055), (1.60, .078), (2.95, .078), (3.05, .086)]), .050, .004, pockets=pk, back=pk), flat(.975), 30)
    disc(p, 0, 0, 0, [(.076, .964), (.080, .968), (.080, 1.032), (.076, 1.036), (0, 1.036)], seg(36, 10), only=9); disc(p, 3.195, 0, 0, [(.160, .957), (.166, .963), (.166, 1.033), (.160, 1.039), (0, 1.039)], seg(48, 12), only=9); ring_bolts(p, 3.195, 0, 1.039, .143, 14, .016, .0045); return p
def crosshead():
    """Split type: two bolted cheeks around the small end, a shoe above and below for the slidebars (their faces are .165 from the axis), and the arm that drives the union link."""
    p = Part(); side = ccw([(-.150, -.150), (.120, -.150), (.150, -.105), (.150, .105), (.120, .150), (-.150, .150), (-.178, .105), (-.120, .062), (-.105, 0), (-.120, -.062), (-.178, -.105)])
    for x in (.930, 1.042): p.always(plate(side, .024, .004), flat(x), 30)
    p.always(box(.090, .100, .240, .006), np.array([[1, 0, 0, .998], [0, 1, 0, .145], [0, 0, 1, 0], [0, 0, 0, 1.]]), 30); rod = np.array([[1, 0, 0, .998], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])
    p.always(lathe([(.080, .190), (.080, .230), (.066, .245), (.060, .285), (.052, .291), (.045, .293), (.045, 2.119)], seg(32, 10)), rod, 35); p.add(nut(.150, .040), rod @ at(0, 0, .245, np.eye(4)), 25)
    for s in (1, -1):
        p.always(box(.112, .372, .026, .005), np.array([[1, 0, 0, .998], [0, 1, 0, -.012], [0, 0, 1, s * .146], [0, 0, 0, 1.]]), 30); p.always(box(.100, .356, .008, .001), np.array([[1, 0, 0, .998], [0, 1, 0, -.012], [0, 0, 1, s * .1605], [0, 0, 0, 1.]]), 30)     # shoe and its white metal
        for y in (-.13, -.05, .03, .11): p.add(nut(.022, .009), np.array([[0, 0, 1, 1.066], [1, 0, 0, y], [0, 1, 0, s * .122], [0, 0, 0, 1.]]), 25)
    disc(p, 0, 0, 0, [(.056, .918), (.056, .932)], seg(24)); disc(p, 0, 0, 1.066, [(.058, 0), (.058, .008), (.052, .012), (.030, .012), (.026, .008), (0, .008)], seg(28)); ring_bolts(p, 0, 0, 1.078, .041, 6, .012, .004)
    arm = ccw(arc(0, -.420, .034, 180, 360, seg(16, 6)) + [(.040, -.200), (.072, -.120), (.072, -.066), (-.072, -.066), (-.072, -.120), (-.040, -.200)]); p.always(plate(arm, .018, .003, pockets=[(ccw([(-.018, -.36), (.018, -.36), (.026, -.20), (-.026, -.20)]), .004)]), flat(1.066), 30)
    for y in (-.050, .050): p.add(nut(.020, .008), pin(y, -.092, 1.083), 25)
    disc(p, 0, -.420, 0, [(.024, 1.060), (.024, 1.152), (.018, 1.155), (0, 1.155)], seg(18)); return p
def lever():
    p = Part(); line = ccw(arc(0, 0, .040, 0, 180, seg(16, 6)) + [(-.036, -.100)] + arc(0, -.176, .044, 160, 200, 3) + [(-.038, -.300), (-.022, -.930)] + arc(0, -1.0, .034, 180, 360, seg(16, 6)) + [(.022, -.930), (.038, -.300)] + arc(0, -.176, .044, -20, 20, 3) + [(.036, -.100)]); pk = [(ccw([(-.022, -.300), (-.011, -.890), (.011, -.890), (.022, -.300)]), .007)]
    p.always(plate(line, .032, .003, pockets=pk, back=pk), flat(1.094), 30)
    for z in (0, -.176): disc(p, 0, z, 0, [(.022, 1.070), (.022, 1.150), (.016, 1.153), (0, 1.153)], seg(16)); p.add(nut(.030, .009), pin(0, z, 1.151), 25)
    disc(p, 0, -1.0, 0, [(.020, 1.088), (.020, 1.154), (.014, 1.157), (0, 1.157)], seg(16)); return p
def jaws(p, y, length, h, flip=1):
    for x in (1.076, 1.128): p.always(plate(ccw(arc(0, 0, h, 90, 270, seg(14, 6)) + [(length, -h * .8), (length, h * .8)]), .016, .002), np.array([[1, 0, 0, 0], [0, flip, 0, y], [0, 0, 1, 0], [0, 0, 0, 1.]]) @ flat(x), 30)
def radius_rod():
    p = Part(); pk = [(sym([(.36, .018), (1.50, .016)]), .008)]; line = ccw([(.14, .030), (.14, -.030), (.21, -.038), (.30, -.034), (1.56, -.030), (1.66, -.032), (1.66, .032), (1.56, .030), (.30, .034), (.21, .038)]); p.always(plate(line, .030, .003, pockets=pk, back=pk), flat(1.095), 30); jaws(p, 0, .20, .040); jaws(p, 1.77, .16, .038, -1)
    disc(p, 0, 0, 0, [(.024, 1.068), (.024, 1.150), (.018, 1.153), (0, 1.153)], seg(18)); p.always(box(.030, .110, .058, .003), np.array([[1, 0, 0, 1.110], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.]]), 30)                    # die pin and die block
    disc(p, .25, 0, 0, [(.046, 1.092), (.046, 1.128), (.030, 1.132), (.022, 1.134), (.022, 1.198), (.017, 1.201), (0, 1.201)], seg(20)); return p
def link():
    """Box link: a slotted plate on the radius of the rod, between two side plates that carry the trunnions."""
    p = Part(); R = 1.77; on = lambda z, d=0: (R - math.sqrt(R * R - z * z) + d, z); n = seg(16, 6); band = lambda e, h: ccw([on(-e + 2 * e * i / n, h(-e + 2 * e * i / n)) for i in range(n + 1)] + [on(e - 2 * e * i / n, -h(e - 2 * e * i / n)) for i in range(n + 1)])
    p.always(plate(band(.41, lambda z: .058), .032, .003, holes=[band(.395, lambda z: .031)]), flat(1.094), 28)
    for x in (1.050, 1.149): p.always(plate(band(.44, lambda z: .034 + .028 * max(0, 1 - (z / .13) ** 2) ** .5), .014, .002), flat(x), 28)
    for s in (1, -1):
        y, z = on(s * .425); p.always(box(.113, .070, .034, .003), np.array([[1, 0, 0, 1.1065], [0, 1, 0, y], [0, 0, 1, z], [0, 0, 0, 1.]]), 30)
        for d in (-.018, .018): p.add(rivet(.018, .004), pin(y + d, z, 1.163), 60)
    disc(p, 0, 0, 0, [(.046, 1.155), (.046, 1.176), (.036, 1.180), (.036, 1.197)], seg(24), only=9); disc(p, 0, 0, 0, [(.036, 1.030), (.036, 1.052)], seg(24), only=9)
    y0, z0 = on(-.42); p.always(plate(ccw([(y0 - .030, z0 + .020)] + arc(.0825, -.550, .040, 180, 360, seg(16, 6)) + [(y0 + .042, z0 + .020)]), .046, .004), flat(1.150), 30)
    disc(p, .0825, -.550, 0, [(.036, 1.194), (.036, 1.203), (.022, 1.203), (.022, 1.250), (.016, 1.253), (0, 1.253)], seg(18)); return p
def flat_rod(L, r0, r1, neck, x, t, bosst, pocket=None):
    p = Part(); pk = [(sym(pocket), t * .3)] if pocket else (); p.always(plate(capsule(r0, r1, L, neck=neck), t, .002, pockets=pk, back=pk), flat(x - t / 2), 30)
    for y, r in ((0, r0), (L, r1)): disc(p, y, 0, x, [(r, -bosst / 2), (r, bosst / 2 - .002), (r - .003, bosst / 2), (0, bosst / 2)], seg(24, 8), only=9)
    return p
def eccentric(): p = flat_rod(1.673, .060, .050, [(.05, .030), (.8, .034), (1.63, .028)], 1.222, .022, .036, [(.13, .017), (.8, .020), (1.56, .015)]); ring_bolts(p, 0, 0, 1.240, .044, 6, .011, .003); return p
def lifting(): return flat_rod(.353, .036, .036, [(.02, .018), (.333, .018)], 1.182, .016, .022)
def union(): return flat_rod(.180, .032, .032, [(.02, .018), (.160, .018)], 1.141, .014, .018)
def spindle():
    p = Part(); jaws(p, 0, .105, .036); p.always(box(.090, .030, .064, .003), np.array([[1, 0, 0, 1.099], [0, 1, 0, .112], [0, 0, 1, -.032], [0, 0, 0, 1.]]) @ at(0, 0, .032, np.eye(4)), 30); M = np.array([[1, 0, 0, 1.070], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])
    p.always(lathe([(.026, .120), (.026, .165), (.020, .170), (.020, .960)], seg(18)), M, 35); p.add(nut(.046, .016), M @ at(0, 0, .172, np.eye(4)), 25); return p


def replaced():
    """node name -> its shape in that node's own frame"""
    out = {}
    for k, f in dict(coupling_rod_front=coupling_front, coupling_rod_rear=coupling_rear, connecting_rod=connecting, crosshead_piston=crosshead, combination_lever=lever, radius_rod=radius_rod, expansion_link=link, eccentric_rod=eccentric, lifting_link=lifting, union_link=union, valve_spindle=spindle).items(): p = f(); out[k + '_L'] = p; out[k + '_R'] = p.mirrored()
    return out
