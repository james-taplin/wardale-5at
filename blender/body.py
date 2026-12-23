"""5AT body: boiler, smokebox, chimney, deflectors, front fairing/valance,
feedwater-heater casing, dome, fittings, cab shell (doors/hatch separate).
u = Blender Y (+ forward), z up, mm. Sources: DIMENSION_SHEET.md."""
from math import sin, cos, tan, pi, radians, sqrt, atan2, asin
import bpy
import bmesh
from mathutils import Matrix, Vector
from geo import Part, mat, finish, rect_section, arc_pts, boolean_diff


def interp(pts, u):
    """piecewise-linear y(u) through [(u, y)...] (any order)."""
    pts = sorted(pts)
    if u <= pts[0][0]:
        return pts[0][1]
    for (u0, y0), (u1, y1) in zip(pts, pts[1:]):
        if u <= u1:
            return y0 + (y1 - y0) * (u - u0) / (u1 - u0)
    return pts[-1][1]


def smooth(pts, u):
    """Monotone cubic Hermite through unequal-spaced drawing stations.

    Shared physical slopes keep tangents continuous at each station. The former
    uniform Catmull-Rom formula kinked at unequal intervals and overshot flats.
    """
    pts = sorted(pts)
    if u <= pts[0][0]:
        return pts[0][1]
    if u >= pts[-1][0]:
        return pts[-1][1]
    ds = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(pts, pts[1:])]
    slopes = [ds[0]]
    for i in range(1, len(pts) - 1):
        a, b = ds[i - 1], ds[i]
        h0, h1 = pts[i][0] - pts[i - 1][0], pts[i + 1][0] - pts[i][0]
        slopes.append(0 if a * b <= 0 else 3 * (h0 + h1) / ((2 * h1 + h0) / a + (h1 + 2 * h0) / b))
    slopes.append(ds[-1])
    for i in range(len(pts) - 1):
        if pts[i][0] <= u <= pts[i + 1][0]:
            p1, p2 = pts[i][1], pts[i + 1][1]
            h = pts[i + 1][0] - pts[i][0]
            t = (u - pts[i][0]) / h
            return ((2*t**3 - 3*t*t + 1)*p1 + (t**3 - 2*t*t + t)*h*slopes[i]
                    + (-2*t**3 + 3*t*t)*p2 + (t**3 - t*t)*h*slopes[i + 1])


# ---------------------------------------------------------------- key numbers
BCL = 2617.0                     # boiler centreline
R_SB = 720.0                     # smokebox radius
U_SB_FRONT = 6490.0
U_BARREL_FRONT, U_BARREL_REAR = 4200.0, 100.0
R_BARREL_F, R_BARREL_R = 903.0, 988.0          # lagged barrel
U_BACKHEAD = -2700.0
U_TR_F, U_TR_R = 450.0, -150.0                 # barrel -> firebox transition
FB_TOP = BCL + R_BARREL_R                      # Belpaire top = 3605
HW = 1300.0                                    # body half width (outer skin)
U_CAB_FRONT, U_CAB_REAR = -1870.0, -5000.0
Z_RB = 2215.0                                  # running board / valance top
Z_VAL_BOT = 2020.0
Z_FLOOR = 1400.0
CAB_EAVE, CAB_ROOF = 3570.0, 3790.0
ROOF_R = (HW ** 2 + (CAB_ROOF - CAB_EAVE) ** 2) / (2 * (CAB_ROOF - CAB_EAVE))
ROOF_C = CAB_ROOF - ROOF_R

# fairing / valance profiles (side elevation)
TOP = [(-5000, Z_RB), (1722, Z_RB), (3000, 2160), (4115, 2077), (5427, 1961), (6122, 1885),
       (6500, 1795), (6662, 1725), (6740, 1700)]
BOT = [(-5000, Z_VAL_BOT), (3300, Z_VAL_BOT), (3500, 1984), (3730, 1922), (4000, 1806), (4153, 1613),
       (4190, 1200), (4230, 841), (6250, 841), (6500, 640), (6740, 420)]
U_FAIR_FRONT = 6740.0


def z_top(u):
    return smooth(TOP, u)


def z_bot(u):
    return min(smooth(BOT, u), z_top(u)-170)


def half_w(u):
    rc = 360.0
    u0 = U_FAIR_FRONT - rc
    if u <= u0:
        return HW
    t = min(1.0, (u - u0) / rc)
    return HW - rc * (1 - sqrt(max(0.0, 1 - t * t)))


def r_top(u):
    t = max(0.0, min(1.0, (u - 4800) / 1600))
    return 60.0 + 190.0 * t*t*(3 - 2*t)


def stripe_z(u):
    return z_top(u) - 105


def ray_radius(poly, a, c=(0.0, BCL)):
    """distance from c along angle a to the first crossing of closed polygon poly [(x, z)]"""
    dx, dz = cos(a), sin(a)
    best = None
    for (x1, z1), (x2, z2) in zip(poly, poly[1:] + poly[:1]):
        ex, ez = x2 - x1, z2 - z1
        den = dx * ez - dz * ex
        if abs(den) < 1e-9:
            continue
        t = ((x1 - c[0]) * ez - (z1 - c[1]) * ex) / den
        s = ((x1 - c[0]) * dz - (z1 - c[1]) * dx) / den
        if t > 0 and -1e-9 <= s <= 1 + 1e-9 and (best is None or t < best):
            best = t
    return best


def r_barrel(u):
    # Own-design 1.35 m tangent blend into the smaller smokebox, replacing the
    # 183 mm radial step. The aft taper, centreline and nose dimensions stay fixed.
    if u >= 4650:
        return R_SB
    if u > 3300:
        t = (u - 3300) / 1350
        r0 = R_BARREL_F + (R_BARREL_R - R_BARREL_F) * (U_BARREL_FRONT - 3300) / (U_BARREL_FRONT - U_BARREL_REAR)
        m0 = -(R_BARREL_R - R_BARREL_F) / (U_BARREL_FRONT - U_BARREL_REAR)
        return (2*t**3 - 3*t*t + 1)*r0 + (t**3 - 2*t*t + t)*1350*m0 + (-2*t**3 + 3*t*t)*R_SB
    t = (U_BARREL_FRONT - u) / (U_BARREL_FRONT - U_BARREL_REAR)
    return R_BARREL_F + (R_BARREL_R - R_BARREL_F) * max(0.0, min(1.0, t))


def ushell(hw, zt, zb, rc, th=22.0, n=6):
    """inverted-U shell outline (x, z): side skirts from zb up to deck at zt."""
    outer = [(-hw, zb)]
    outer += [(-hw + rc - rc * cos(a), zt - rc + rc * sin(a)) for a in [pi / 2 * i / n for i in range(n + 1)]]
    outer += [(hw - rc + rc * cos(a), zt - rc + rc * sin(a)) for a in [pi / 2 - pi / 2 * i / n for i in range(n + 1)]]
    outer += [(hw, zb)]
    ri = max(rc - th, 4.0)
    inner = [(hw - th, zb)]
    inner += [(hw - th - ri + ri * cos(a), zt - th - ri + ri * sin(a)) for a in [pi / 2 * i / n for i in range(n + 1)]]
    inner += [(-hw + th + ri - ri * cos(a), zt - th - ri + ri * sin(a)) for a in [pi / 2 - pi / 2 * i / n for i in range(n + 1)]]
    inner += [(-hw + th, zb)]
    return outer + inner


def belpaire(hw_top=900.0, top=FB_TOP, r_sh=330.0, z_waist=2100.0, z_narrow=1950.0, hw_low=600.0, z_bot=1450.0, n=8):
    pts = [(-hw_low, z_bot), (hw_low, z_bot), (hw_low, z_narrow), (hw_top, z_waist)]
    pts += [(hw_top - r_sh + r_sh * cos(a), top - r_sh + r_sh * sin(a)) for a in [pi / 2 * i / n for i in range(n + 1)]]
    pts += [(-hw_top + r_sh - r_sh * cos(a), top - r_sh + r_sh * sin(a)) for a in [pi / 2 - pi / 2 * i / n for i in range(n + 1)]]
    pts += [(-hw_top, z_waist), (-hw_low, z_narrow)]
    return pts


def stadium(hl, hw, n=10, cy=0.0):
    """plan outline (x, y): straight sides along y, round ends."""
    pts = [(hw * cos(a), cy + (hl - hw) + hw * sin(a)) for a in [0 + pi * i / n for i in range(n + 1)]]
    pts += [(hw * cos(a), cy - (hl - hw) + hw * sin(a)) for a in [pi + pi * i / n for i in range(n + 1)]]
    return pts


def build(COLL, M):
    """M: dict of material indices."""
    B, Y, K, BR, DK, OR, GL, LENS, SOOT = (M['blue'], M['yellow'], M['black'], M['bright'], M['dark'],
                                          M['orange'], M['glass'], M['lens'], M['soot'])
    out = {}
    cb = COLL['body']

    # ---------------------------------------------------------- boiler
    p = Part()
    profile = [(U_TR_F, 0.1), (U_TR_F, r_barrel(U_TR_F)), (3300, r_barrel(3300))]
    profile += [(3300 + 1350*i/36, r_barrel(3300 + 1350*i/36)) for i in range(1, 37)]
    profile += [(U_SB_FRONT - 40, R_SB), (U_SB_FRONT - 40, R_SB + 18),
                (U_SB_FRONT, R_SB + 18), (U_SB_FRONT, 0.1)]
    # smooth transition: round barrel morphs into the square-topped Belpaire wrapper
    NA = 64
    rc = r_barrel(U_TR_F)
    rb = [ray_radius(belpaire(), 2 * pi * k / NA) for k in range(NA)]
    secs = []
    for i in range(13):
        t = i / 12
        w = t * t * (3 - 2 * t)
        u = U_TR_F + (U_TR_R - U_TR_F) * t
        pts = []
        for k in range(NA):
            a = 2 * pi * k / NA
            r = rc + (rb[k] - rc) * w
            pts.append((r * cos(a), BCL + r * sin(a)))
        secs.append((u, pts))
    # One continuous outer mesh avoids coincident end caps and shading seams at
    # the round-to-Belpaire join; only the actual back and front are capped.
    wrapper = [(U_BACKHEAD, secs[-1][1])] + list(reversed(secs))
    wrapper += [(u, [(r*cos(2*pi*k/NA), BCL+r*sin(2*pi*k/NA)) for k in range(NA)])
                for u, r in profile[2:-1]]
    p.loft(wrapper, B)
    for ub in (3720, 2620, 1420, 520):                       # boiler bands
        r, r1 = r_barrel(ub) + 4, r_barrel(ub + 45) + 4
        p.lathe([(ub, r - 8), (ub + 45, r1 - 8), (ub + 45, r1), (ub, r)], BR, axis='Y', seg=64, nocap=True, closed=True,
                M=Matrix.Translation((0, 0, BCL)))
    # Belpaire firebox, U_BARREL_REAR -> backhead
    p.loft([(U_BACKHEAD - 30, belpaire(hw_top=880, top=FB_TOP - 20, r_sh=310, hw_low=580)),
            (U_BACKHEAD + 1, belpaire(hw_top=880, top=FB_TOP - 20, r_sh=310, hw_low=580))], K)   # backhead plate
    for uu in (-571, -790, -1010, -1225, -1444):            # washout plug covers
        for sx in (1, -1):
            p.cyl(sx * 895, sx * 918, 34, BR, seg=16, M=Matrix.Translation((0, uu, 2992)))
    # smokebox + saddle + door
    dome = [(U_SB_FRONT - 2, 0.1), (U_SB_FRONT - 2, R_SB + 5)] +         [(U_SB_FRONT + 300 * sin(a), max(0.1, (R_SB + 5) * cos(a))) for a in [pi / 2 * i / 12 for i in range(1, 13)]]
    p.lathe(dome, Y, axis='Y', seg=64, closed=True, M=Matrix.Translation((0, 0, BCL)))
    # The painting shows a smooth door with a small high lamp, no central silver boss.
    # Rounded support casting, buried into the boiler and running-board crown.
    p.loft([(u, [(x, z + 1970) for x, z in rect_section(740, width, r=110, n=8)])
            for u, width in ((4000, 900), (4140, 1120), (4800, 1120), (5000, 900))], B)
    out['boiler'] = finish(p, 'boiler', bevel=0, coll=cb)

    # ---------------------------------------------------------- chimney (double, one casing)
    p = Part()
    cu = 5118.0
    secs = [(z, stadium(hl, hw, n=24, cy=cu)) for z, hl, hw in
            ((3217, 560, 300), (3300, 600, 335), (3340, 603, 333),
             (3370, 587, 315), (3400, 567, 296), (3427, 560, 290),
             (3845, 570, 285), (3860, 580, 291), (3872, 609, 306),
             (3882, 620, 312), (3904, 620, 312), (3914, 610, 302))]
    p.loft(secs, K, axis='Z')
    cut = Part()
    for du in (-270, 270):
        cut.lathe([(3345, 175), (3600, 190), (3875, 212), (3914, 225), (3970, 225)],
                SOOT, axis='Z', seg=48, nocap=True, closed=False,
                M=Matrix.Translation((0, cu + du, 0)))
    shell = boolean_diff(p, cut)
    p = Part()
    p.merge_mesh(shell, m=K)
    bmesh.ops.recalc_face_normals(p.bm, faces=p.bm.faces)
    for face in p.bm.faces:
        c = face.calc_center_median()
        if any((c.x*c.x + (c.y-cu-du)**2 < 226**2 and c.z < 3914
                and face.normal.dot(Vector((c.x, c.y-cu-du, 0))) < -1)
               for du in (-270, 270)) or (3344 < c.z < 3346):
            face.material_index = SOOT
    out['chimney'] = finish(p, 'chimney', bevel=0, coll=cb)

    # ---------------------------------------------------------- smoke deflectors
    p = Part()
    defl = []
    defl += [(3900, 2300), (6780, 2010)]
    defl += arc_pts(6780, 2010 + 160, 160, -pi / 2, 0, 6)[1:]
    defl += arc_pts(6940 - 260, 3204 - 260, 260, 0, pi / 2, 8)
    defl += [(3960, 3204)] + arc_pts(3960, 3144, 60, pi / 2, pi, 4)[1:]
    for sx in (1, -1):
        x0, x1 = (1168, 1188) if sx > 0 else (-1188, -1168)
        slot = Part()
        slot.prism([(6640, 2700), (6760, 2700), (6760, 2930), (6640, 2930)], x0 - 5, x1 + 5, K)
        plate = Part()
        plate.prism(defl, x0, x1, K)
        p.merge_mesh(boolean_diff(plate, slot), m=K)
        for uu, zz in ((4300, 2900), (5900, 2900), (5900, 2350), (4300, 2500)):      # stays to smokebox
            p.cyl(sx * 600, sx * 1170, 22, K, seg=12, M=Matrix.Translation((0, uu, zz)))
    out['deflectors'] = finish(p, 'smoke_deflectors', bevel=4, coll=cb)

    # ---------------------------------------------------------- fairing + valance (one loft, U shell)
    p = Part()
    us = sorted(set([U_CAB_FRONT, -1000, 0, 1000, 6470] + list(range(1722, 6380, 60)) +
                    [u for u, z in TOP + BOT if U_CAB_FRONT <= u <= U_FAIR_FRONT] +
                    [6380 + 360*sin(pi/2*i/24) for i in range(25)]))
    p.loft([(u, ushell(half_w(u), z_top(u), z_bot(u), r_top(u))) for u in us], B)
    # Merge headlight cheeks into the nose before opening the optics: this
    # avoids an intersecting cylindrical housing seam in the streamlined skin.
    cheeks=Part()
    for sx in (-1,1):
        pose=Matrix.Translation((sx*940,0,1570)) @ Matrix.Rotation(radians(-sx*15),4,'Y')
        cheeks.loft([(u,[(r*cos(2*pi*i/48),r*.82*sin(2*pi*i/48)) for i in range(48)])
                     for u,r in ((6400,110),(6500,186),(6660,184),(6748,172))],B,M=pose)
    shell=boolean_diff(p,cheeks,operation='UNION')
    p=Part();p.merge_mesh(shell,m=B)
    # Real through-openings in the shell, backed by recessed step pockets and
    # a dark well under the smokebox. Dimensions are interpretation of the art.
    notch = [(-390, 1570), (390, 1570), (630, 2020), (-630, 2020)]
    step_specs = ((6100, 1370, 300, 220), (6260, 955, 290, 180))
    def step_outline(u, z, w, h):
        corners=[(-.50,-.50),(.50,-.50),(.42,-.10),(.10,.48),(-.08,.50),(-.34,.12)]
        pts=[Vector((a*w,b*h)) for a,b in corners]
        rounded=[]
        for i,pt in enumerate(pts):
            start=pt+(pts[i-1]-pt).normalized()*22
            end=pt+(pts[(i+1)%len(pts)]-pt).normalized()*22
            for k in range(6):
                t=k/5; q=(1-t)**2*start+2*(1-t)*t*pt+t*t*end
                rounded.append((u+q.x,z+q.y))
        return rounded
    def front_cuts(include_steps):
        q = Part()
        q.loft([(6120, notch), (6830, notch)], K)
        for sx in (-1, 1):
            # Oval headlights: the long axis rises towards the outer shoulder.
            lamp_pose = Matrix.Translation((sx*940, 0, 1570)) @ Matrix.Rotation(radians(-sx*15), 4, 'Y')
            oval = [(148*cos(2*pi*i/40), 148*.82*sin(2*pi*i/40)) for i in range(40)]
            q.loft([(6470, oval), (6810, oval)], K, M=lamp_pose)
            if include_steps:
                for u,z,w,h in step_specs:
                    q.prism(step_outline(u,z,w,h), min(sx*1010,sx*1400), max(sx*1010,sx*1400), K)
        return q
    shell = boolean_diff(p, front_cuts(True))
    p = Part()
    p.merge_mesh(shell, m=B)
    # front panel (yellow), closes the U at the nose
    hwf, ztf, zbf, rcf = half_w(U_FAIR_FRONT), z_top(U_FAIR_FRONT), z_bot(U_FAIR_FRONT), r_top(U_FAIR_FRONT)
    front = ushell(hwf, ztf, zbf, rcf)[:2 * 7 + 2]
    panel = Part()
    panel.loft([(U_FAIR_FRONT - 25, front), (U_FAIR_FRONT + 2, front)], B)
    p.merge_mesh(boolean_diff(panel, front_cuts(False)), m=B)
    yellow_front = ushell(hwf, ztf, 820, rcf)[:16]
    yellow_front += [(hwf-80+80*cos(a),820+80*sin(a)) for a in [-pi/2*i/8 for i in range(1,9)]]
    yellow_front += [(-hwf+80+80*cos(a),820+80*sin(a)) for a in [-pi/2-pi/2*i/8 for i in range(9)]]
    panel = Part()
    panel.loft([(U_FAIR_FRONT + 2.5, yellow_front), (U_FAIR_FRONT + 4, yellow_front)], Y)
    p.merge_mesh(boolean_diff(panel, front_cuts(False)), m=Y)
    # Shallow projecting lower lip, with rounded ends and a rolled leading edge.
    p.loft([(u, [(x, z+zc) for x,z in rect_section(h,w,r=min(h/2-1,28),n=8)])
            for u,w,h,zc in ((6700,2*hwf-30,95,465), (6790,2*hwf+85,62,440),
                             (6820,2*hwf+60,36,433))], B)
    # Well under the door: recessed bottom, sloping cheeks and back wall.
    prev=None
    for u in sorted(set([6122,U_FAIR_FRONT]+[uu for uu in us if 6122<uu<U_FAIR_FRONT])):
        top=z_top(u)-22
        width=390+(top-1570)*240/450
        ring=p.ring([(-390,u,1570),(390,u,1570),(width,u,top),(-width,u,top)])
        if prev:
            for i in (0,1,3):
                f=p.bm.faces.new((prev[i],prev[(i+1)%4],ring[(i+1)%4],ring[i]));f.material_index=K
        else:
            f=p.bm.faces.new(ring);f.material_index=K
        prev=ring
    # Closed pockets, each with a real tread and a slim visible metal edge.
    for sx in (-1,1):
        for u,z,w,h in step_specs:
            outline=step_outline(u,z,w,h)
            inner=p.ring([(sx*1070,yy,zz) for yy,zz in outline])
            outer=p.ring([(sx*(HW-22),yy,zz) for yy,zz in outline])
            for f in p.bridge(inner,outer): f.material_index=DK
            f=p.bm.faces.new(inner); f.material_index=K
            lo,hi=sorted((sx*1070,sx*1304))
            p.box(lo,hi,u-w*.30,u+w*.25,z-h/2+1,z-h/2+14,DK)
            lo,hi=sorted((sx*1292,sx*1305))
            p.box(lo,hi,u-w*.30,u+w*.25,z-h/2+2,z-h/2+17,BR)
    # yellow wrap at the front corners + orange swoosh, as thin skins on the side face
    for sx in (1, -1):
        def skin(u0, u1, zlo, zhi, m, off, step=20):
            # Share the underlying skin stations, especially around the nose's
            # near-vertical plan tangent: independent chords clip through it.
            uu = sorted(set([u0, u1] + [u for u in us if u0 < u < u1]))
            lo = [(sx * (half_w(u) + off), u, zlo(u)) for u in uu]
            hi = [(sx * (half_w(u) + off), u, zhi(u)) for u in uu]
            vlo = [p.bm.verts.new(v) for v in lo]
            vhi = [p.bm.verts.new(v) for v in hi]
            for i in range(len(uu) - 1):
                f = p.bm.faces.new((vlo[i], vlo[i + 1], vhi[i + 1], vhi[i]))
                f.material_index = m
        skin(6470, U_FAIR_FRONT, lambda u: max(z_bot(u) + 1,820), lambda u: z_top(u) - r_top(u), Y, 1.5)
        # The reference lining returns around the cylinder fairing. It does not
        # follow the outer nose down to the leading wheel. Constant-width ribbon
        # in the flat side plane, with an explicit rounded returning sweep.
        path = [(u, stripe_z(u)) for u in sorted(set([U_CAB_FRONT, 3300] + [u for u in us if U_CAB_FRONT < u < 3300]))]
        def bez(a, b, c, d):
            return [tuple((1-t)**3*a[j] + 3*(1-t)**2*t*b[j] + 3*(1-t)*t*t*c[j] + t**3*d[j] for j in range(2))
                    for t in [i/48 for i in range(1,49)]]
        path += bez(path[-1], (4420, stripe_z(3300)-85), (5640, 2020), (5640, 1460))
        path += bez(path[-1], (5640, 1020), (5200, 990), (4300, 990))
        left, right = [], []
        for i, (u,z) in enumerate(path):
            a, b = path[max(i-1,0)], path[min(i+1,len(path)-1)]
            tangent = Vector((b[0]-a[0], b[1]-a[1])).normalized()
            n = Vector((-tangent.y, tangent.x))*36
            left.append(p.bm.verts.new((sx*(HW+2),u+n.x,z+n.y)))
            right.append(p.bm.verts.new((sx*(HW+2),u-n.x,z-n.y)))
        for i in range(len(path)-1):
            f = p.bm.faces.new((left[i],right[i],right[i+1],left[i+1]))
            f.material_index = OR
    out['fairing'] = finish(p, 'fairing_valance', bevel=0, coll=cb, smooth_angle=50)

    # ---------------------------------------------------------- feedwater heater casing + dome + fittings
    p = Part()
    u0, u1 = 1760.0, 4270.0
    secs = []
    for i in range(65):
        t = i / 64
        u = u0 + (u1 - u0) * t
        e = 1.0
        if t < 0.12:
            e = sqrt(max(0.0, 1 - ((0.12 - t) / 0.12) ** 2))
        elif t > 0.85:
            e = sqrt(max(0.0, 1 - ((t - 0.85) / 0.15) ** 2))
        e = max(e, 0.01)
        hw = max(15, 500 * e)
        crown = BCL + r_barrel(u)
        top = crown - 8 + (3667 - crown + 8) * e
        rr = min(180.0, hw - 5, (top - 3260) / 2 - 1)
        secs.append((u, [(x, z) for x, z in rect_section(top - 3260, 2 * hw, 0, r=rr, n=4)]))
        secs[-1] = (u, [(x, z + (top + 3260) / 2) for x, z in secs[-1][1]])
    p.loft(secs, B)
    # dome
    secs = []
    for i in range(15):
        t = i / 14
        u = 62 + (834 - 62) * t
        e = sin(pi * t) ** 0.6
        hw = max(260 * e, 15)
        h = max(270 * e, 10)
        base = BCL + r_barrel(u) - 90
        pts = [(hw * cos(a), base + 90 + h * sin(a)) for a in [pi * k / 16 for k in range(17)]]
        pts += [(-hw, base), (hw, base)]
        secs.append((u, pts))
    p.loft(secs, B)
    # safety valves + whistle on firebox top
    for uu, xx in ((-1480, -130), (-1480, 130)):
        p.cyl(FB_TOP - 10, FB_TOP + 90, 85, BR, axis='Z', seg=24, M=Matrix.Translation((xx, uu, 0)))
        p.cyl(FB_TOP + 90, FB_TOP + 160, 62, BR, axis='Z', seg=24, M=Matrix.Translation((xx, uu, 0)))
        p.cyl(FB_TOP + 160, FB_TOP + 175, 75, BR, axis='Z', seg=24, M=Matrix.Translation((xx, uu, 0)))
    p.cyl(FB_TOP - 10, FB_TOP + 100, 22, BR, axis='Z', seg=12, M=Matrix.Translation((0, -1720, 0)))
    # Bell mouth and annular windway: an open 24 mm notch beneath a hollow bell.
    # The central stem joins the bell internally; no floating cap or painted slot.
    p.cyl(FB_TOP + 90, FB_TOP + 112, 52, BR, axis='Z', seg=24, M=Matrix.Translation((0, -1720, 0)))
    p.cyl(FB_TOP + 100, FB_TOP + 325, 14, BR, axis='Z', seg=12, M=Matrix.Translation((0, -1720, 0)))
    p.lathe([(FB_TOP + 136, 51), (FB_TOP + 150, 55), (FB_TOP + 330, 55),
             (FB_TOP + 330, 45), (FB_TOP + 148, 45)], BR, axis='Z', seg=24, nocap=True,
            M=Matrix.Translation((0, -1720, 0)))
    p.cyl(FB_TOP + 330, FB_TOP + 345, 62, BR, axis='Z', seg=20, M=Matrix.Translation((0, -1720, 0)))
    # boiler handrails (z 3240) with stanchions
    zr = 3240.0
    for sx in (1, -1):
        uu = [3900 - 300 * i for i in range(int((3900 + 1840) / 300) + 1)]

        def xr(u):
            if U_TR_R < u < U_TR_F:
                t = (U_TR_F - u) / (U_TR_F - U_TR_R)
                w = t * t * (3 - 2 * t)
                return xr(U_TR_F) + (975 - xr(U_TR_F)) * w
            if u >= U_TR_F:
                return sqrt(max(0.0, r_barrel(u) ** 2 - (zr - BCL) ** 2)) + 75
            return 900 - 330 + sqrt(max(0.0, 330 ** 2 - (zr - (FB_TOP - 330)) ** 2)) + 75 if zr > FB_TOP - 330 else 975
        circ = [(16 * cos(a), 16 * sin(a)) for a in [2 * pi * k / 6 for k in range(6)]]
        p.loft([(u, [(sx * xr(u) + cx, zr + cz) for cx, cz in circ]) for u in uu], BR)
        for u in uu[::3]:
            x_in = xr(u) - 80
            p.cyl(sx * x_in, sx * xr(u), 10, BR, seg=10, M=Matrix.Translation((0, u, zr)))
    out['fittings'] = finish(p, 'boiler_fittings', bevel=0, coll=cb)

    # ---------------------------------------------------------- compressor (left) + feed pump (right)
    p = Part()
    for uu, r, z0, z1 in ((-1150, 125, 950, 1780), (-1470, 105, 1000, 1760)):          # Tolkien 2-stage compressor
        p.cyl(z0, z1, r, DK, axis='Z', seg=28, M=Matrix.Translation((-1110, uu, 0)))
        p.cyl(z1, z1 + 40, r + 15, K, axis='Z', seg=28, M=Matrix.Translation((-1110, uu, 0)))
        for zz in (z0 + 120, (z0 + z1) / 2, z1 - 120):
            p.cyl(zz, zz + 25, r + 12, K, axis='Z', seg=28, M=Matrix.Translation((-1110, uu, 0)))
    p.box(-1110 - 80, -600, -1600, -1020, 1780, 1840, K)
    p.cyl(1100, 1690, 140, DK, axis='Z', seg=28, M=Matrix.Translation((1110, -1300, 0)))   # KP4 feed pump
    p.cyl(780, 1100, 115, DK, axis='Z', seg=28, M=Matrix.Translation((1110, -1300, 0)))
    p.cyl(1690, 1740, 158, K, axis='Z', seg=28, M=Matrix.Translation((1110, -1300, 0)))
    p.box(600, 1180, -1420, -1180, 1740, 1800, K)
    out['aux'] = finish(p, 'compressor_feedpump', bevel=0, coll=cb)

    # ---------------------------------------------------------- front lamps
    # Oval headlamps and small inner markers follow the painting. Marker lenses
    # are separate white/red objects in one aperture for native switching later.
    p = Part()
    F = U_FAIR_FRONT
    for sx in (1, -1):
        Mh = Matrix.Translation((sx*940,0,1570)) @ Matrix.Rotation(radians(-sx*15),4,'Y')
        def oval(rad):
            return [(rad*cos(2*pi*i/48),rad*.82*sin(2*pi*i/48)) for i in range(48)]
        p.loft([(6736,oval(172)),(6758,oval(174)),(6770,oval(164)),
                (6770,oval(144)),(6740,oval(144))],BR,M=Mh,cap=False)
        p.lathe([(F+4,64),(F+16,65),(F+24,59),(F+24,50),(F+4,50)],BR,
                axis='Y',seg=24,closed=True,M=Matrix.Translation((sx*625,0,1620)))
    # A small rounded rectangular lamp high on the domed smokebox door.
    p.loft([(u,[(x,z+3210) for x,z in rect_section(h,w,r=36,n=8)])
            for u,h,w in ((6635,112,172),(6688,112,172),(6700,94,150))],BR)
    out['lamps'] = finish(p, 'front_lamps', coll=cb)

    def lens(name, x, u, z, r, m, depth=12, aspect=1, roll=0, rectangular=False):
        q = Part()
        if rectangular:
            q.loft([(uu,rect_section(72,126,r=27,n=6)) for uu in (-depth,0)],m)
        else:
            q.lathe([(-depth,0.1),(-depth,r),(0,r*.98),(3,0.1)],m,axis='Y',seg=48,closed=True)
            for v in q.bm.verts: v.co.z *= aspect
        ob = finish(q, name, coll=cb)
        ob.location = (x/1000,u/1000,z/1000)
        ob.rotation_euler.y = radians(roll)
        LAMPS.append(dict(name=name, object=ob.name, colour='red' if m == M['red_lens'] else 'white', end='front',
                          pos_mm=[x,u,z], note='HeadlightProxy renderer; dual marker colours share one aperture'))
    for sx, nm in ((1, 'R'), (-1, 'L')):
        lens('lamp_F_head_white_'+nm,sx*940,6768,1570,143,LENS,aspect=.82,roll=-sx*15)
        lens('lamp_F_marker_white_'+nm,sx*625,F+23,1620,50,LENS)
        # Red element sits behind the white optic; controller will switch modes.
        lens('lamp_F_marker_red_'+nm,sx*625,F+20,1620,48,M['red_lens'])
    lens('lamp_F_smokebox_white',0,6701,3210,63,LENS,rectangular=True)

    # ---------------------------------------------------------- battery box (under the cab footplate, fireman's side)
    # behind the trailing coupled wheel, hung from the frame below the cab floor: out of sight, out of the weather,
    # lid faces outward for servicing from the ground, padlocked hasp.
    p = Part()
    G_ = M['grey']
    bx0, bx1, bu0, bu1, bz0, bz1 = 700.0, 1180.0, -4120.0, -3680.0, 840.0, 1320.0
    p.box(bx0, bx1, bu0, bu1, bz0, bz1, G_)                                       # box
    p.box(bx1, bx1 + 18, bu0 + 15, bu1 - 15, bz0 + 15, bz1 - 15, G_)              # outward lid
    for zz in (bz0 + 60, bz1 - 60):                                                # lid hinges (bottom) / stiffeners
        p.box(bx1 + 18, bx1 + 30, bu0 + 30, bu1 - 30, zz - 12, zz + 12, K)
    for uu in (bu0 + 90, bu1 - 90):                                                # lid catches
        p.box(bx1 + 18, bx1 + 40, uu - 25, uu + 25, bz1 - 110, bz1 - 70, BR)
    p.box(bx1 + 18, bx1 + 46, -3915, -3885, bz1 - 150, bz1 - 60, BR)              # hasp
    p.box(bx1 + 46, bx1 + 62, -3925, -3875, bz1 - 175, bz1 - 135, BR)             # padlock
    for uu in (bu0 + 40, bu1 - 40):                                                # hangers to the frame + floor
        p.box(595, bx0, uu - 30, uu + 30, bz1 - 140, bz1 - 110, K)
        p.box(bx0 + 10, bx1 - 10, uu - 20, uu + 20, bz1, 1340, K)
    for uu in (-4040, -3760):                                                      # vent louvres on the outer face
        for k in range(4):
            zz = bz0 + 120 + 55 * k
            p.box(bx1 + 18, bx1 + 28, uu - 50, uu + 50, zz, zz + 14, K)
    p.cyl(1000, 1395, 22, K, axis='Z', seg=10, M=Matrix.Translation((760, -3740, 0)))   # cable conduit up into the cab
    out['battery'] = finish(p, 'battery_box', bevel=3, coll=cb)

    # ---------------------------------------------------------- turbo-generator (front deck, behind the fireman's deflector)
    # small turbo-generator on the deck between smokebox and deflector; fed from a stop valve on the barrel front,
    # exhausts into the smokebox side; conduit runs back along the running-board edge to the cab.
    p = Part()
    ux0, ux1, xg = 4520.0, 4980.0, 940.0
    zd = max(z_top(ux0), z_top(ux1))                                              # deck slopes down forward
    zb = zd + 40                                                                   # level bed top
    p.box(xg - 110, xg + 110, ux0, ux1, min(z_top(ux0), z_top(ux1)) - 15, zb, K)  # bed plate
    TG = Matrix.Translation((xg, 0, zb + 105))
    p.lathe([(4550, 45), (4565, 82), (4690, 82), (4705, 60)], DK, axis='Y', seg=24, closed=False, M=TG)   # turbine
    p.lathe([(4550, 0.1), (4550, 45)], DK, axis='Y', seg=24, closed=False, M=TG)
    p.lathe([(4705, 96), (4930, 96), (4950, 70), (4960, 0.1)], M['grey'], axis='Y', seg=24, closed=False, M=TG)  # generator
    p.lathe([(4705, 0.1), (4705, 96)], M['grey'], axis='Y', seg=24, closed=False, M=TG)
    for uu in (4740, 4800, 4860, 4910):                                           # cooling bands
        p.lathe([(uu, 101), (uu + 12, 101), (uu + 12, 95), (uu, 95)], K, axis='Y', seg=24, closed=True, M=TG)
    for uu in (4600, 4880):                                                        # feet
        p.box(xg - 80, xg + 80, uu - 30, uu + 30, zb, zb + 60, K)
    p.box(xg + 60, xg + 130, 4800, 4880, zb + 120, zb + 190, K)                     # terminal box
    # steam feed: turbine end -> up -> back to a stop valve on the barrel front
    zs = 2420.0
    p.cyl(zb + 105, zs, 15, BR, axis='Z', seg=10, M=Matrix.Translation((xg, 4540, 0)))
    p.cyl(4000, 4540, 15, BR, axis='Y', seg=10, M=Matrix.Translation((xg, 0, zs)))
    p.cyl(860, xg, 15, BR, seg=10, M=Matrix.Translation((0, 4000, zs)))
    p.cyl(855, 905, 34, BR, seg=12, M=Matrix.Translation((0, 4000, zs)))          # stop valve body
    p.cyl(zs + 30, zs + 80, 8, BR, axis='Z', seg=8, M=Matrix.Translation((885, 4000, 0)))
    p.cyl(zs + 80, zs + 86, 30, K, axis='Z', seg=12, M=Matrix.Translation((885, 4000, 0)))   # handwheel
    # exhaust: turbine casing top -> up -> into the smokebox side
    ze = 2560.0
    p.cyl(zb + 185, ze, 20, BR, axis='Z', seg=10, M=Matrix.Translation((xg, 4630, 0)))
    p.cyl(700, xg, 20, BR, seg=10, M=Matrix.Translation((0, 4630, ze)))
    p.cyl(700, 730, 34, K, seg=12, M=Matrix.Translation((0, 4630, ze)))          # flange on the smokebox
    # conduit: terminal box -> down to the deck edge -> back along the running board to the cab front
    xc = HW - 60
    zc = z_top(4840) + 14                                                         # runs under the deflector's lower edge
    p.cyl(xg + 130, 1100, 10, K, seg=8, M=Matrix.Translation((0, 4840, zb + 150)))
    p.cyl(zc, zb + 150, 10, K, axis='Z', seg=8, M=Matrix.Translation((1100, 4840, 0)))
    p.cyl(1100, xc, 10, K, seg=8, M=Matrix.Translation((0, 4840, zc)))
    us = [4840 - 200 * i for i in range(int((4840 + 1700) / 200) + 1)] + [-1700]
    circ = [(10 * cos(a), 10 * sin(a)) for a in [2 * pi * k / 6 for k in range(6)]]
    p.loft([(u, [(xc + cx, z_top(u) + 14 + cz) for cx, cz in circ]) for u in sorted(set(us))], K)
    p.box(xc - 22, xc + 22, -1730, -1680, Z_RB, Z_RB + 30, K)                     # gland into the running board
    out['electrical_equipment'] = finish(p, 'electrical_equipment', bevel=0, coll=cb)

    # ---------------------------------------------------------- cab
    cc = COLL['cab']
    lean = atan2(U_CAB_FRONT - (-2531), CAB_EAVE - Z_RB)           # front rake (leans back, ~26 deg)
    tanl = (2531 + U_CAB_FRONT) / (CAB_EAVE - Z_RB)                  # 661/1355
    PLAN = radians(40.0)                                           # facets angled back towards the cab sides
    X_IN = 880.0                                                   # facet inner edge (firebox shoulder)
    D_IN = (HW - X_IN) * tan(PLAN)                                 # inner edge is this far ahead of the side

    def z_roof(x):
        return ROOF_C + sqrt(max(0.0, ROOF_R ** 2 - x * x))

    def z_fb(x):
        ax = abs(x)
        if ax <= 570:
            return FB_TOP
        return FB_TOP - 330 + sqrt(max(0.0, 330 ** 2 - (min(ax, 900) - 570) ** 2))

    def slab(part, pts, off, m):
        """planar polygon pts (world mm, ordered) extruded by vector off."""
        a = part.ring([tuple(q) for q in pts])
        b = part.ring([tuple(Vector(q) + off) for q in pts])
        faces = part.bridge(a, b)
        faces.append(part.bm.faces.new(list(reversed(a))))
        faces.append(part.bm.faces.new(b))
        for f_ in faces:
            f_.material_index = m

    # cab sides with window + door openings
    p = Part()
    side = [(U_CAB_FRONT, Z_VAL_BOT), (U_CAB_FRONT, Z_RB), (-2531, CAB_EAVE), (U_CAB_REAR, CAB_EAVE),
            (U_CAB_REAR, 1146), (-3650, 1146), (-3610, 1500), (-3470, 1850), (-3300, Z_VAL_BOT)]
    win = [(u, z) for u, z in rect_section(3146 - 2481, 4061 - 2771, 0, r=70, n=4)]
    win = [(-(2771 + 4061) / 2 + x, (2481 + 3146) / 2 + z) for x, z in win]
    door = [(-(4130 + 4740) / 2 + x, (1223 + 3100) / 2 + z) for x, z in rect_section(3100 - 1223, 4740 - 4130, 0, r=80, n=4)]
    for sx in (1, -1):
        x0, x1 = (HW - 25, HW) if sx > 0 else (-HW, -HW + 25)
        plate = Part()
        plate.prism(side, x0, x1, B)
        cut = Part()
        cut.prism(win, x0 - 10, x1 + 10, B)
        cut.prism(door, x0 - 10, x1 + 10, B)
        p.merge_mesh(boolean_diff(plate, cut), m=B)
        # fixed front pane + mullion (rear pane slides: separate object)
        gx = sx * (HW - 12)
        p.prism([(-2766, 2476), (-3482, 2476), (-3482, 3151), (-2766, 3151)], gx - 3, gx + 3, GL)
        p.box(min(sx * (HW - 24), sx * (HW + 5)), max(sx * (HW - 24), sx * (HW + 5)), -3480, -3440, 2481, 3146, K)
        for zz in (2470, 3150):                                       # sliding-pane tracks (inside)
            p.box(min(sx * (HW - 40), sx * (HW - 25)), max(sx * (HW - 40), sx * (HW - 25)), -4070, -2770, zz - 12, zz + 12, K)
        # orange stripe continues along cab side
        for ua, ub in ((U_CAB_REAR, -4740), (-4130, U_CAB_FRONT)):
            p.box(min(sx * HW, sx * (HW + 2)), max(sx * HW, sx * (HW + 2)), ua, ub, stripe_z(0) - 36, stripe_z(0) + 36, OR)
        # handrails beside the door
        for uu in (-4040, -4870):
            p.cyl(1300, 2450, 16, BR, axis='Z', seg=10, M=Matrix.Translation((sx * (HW + 45), uu, 0)))
            for zz in (1330, 2420):
                p.cyl(sx * HW, sx * (HW + 45), 9, BR, seg=8, M=Matrix.Translation((0, uu, zz)))
        # steps
        for zz in (520, 880):
            p.box(min(sx * 1150, sx * HW), max(sx * 1150, sx * HW), -4690, -4180, zz, zz + 30, K)
        p.box(min(sx * (HW - 25), sx * HW), max(sx * (HW - 25), sx * HW), -4700, -4680, 500, 1146, K)
        p.box(min(sx * (HW - 25), sx * HW), max(sx * (HW - 25), sx * HW), -4190, -4170, 500, 1146, K)

    # angled front facets, each with a large window (painting) --------------------------
    for sx, nm in ((1, 'R'), (-1, 'L')):
        Pi = Vector((sx * X_IN, U_CAB_FRONT + D_IN, Z_RB))
        Po = Vector((sx * HW, U_CAB_FRONT, Z_RB))
        W = (Po - Pi).length
        e1 = (Po - Pi) / W
        Hd = Vector((0, -sin(lean), cos(lean)))                 # up the rake: keeps the outer edge on the cab side
        nn = e1.cross(Hd).normalized()
        inward = nn if nn.y < 0 else -nn                         # into the cab

        def P(a, t, Pi=Pi, e1=e1, Hd=Hd):
            return Pi + e1 * a + Hd * t

        def t_top(a, Pi=Pi, e1=e1):
            return (z_roof(abs(Pi.x + e1.x * a)) - Z_RB) / cos(lean)
        outline = [P(0, 0), P(W, 0)] + [P(W - W * k / 12, t_top(W - W * k / 12)) for k in range(13)]
        plate = Part()
        slab(plate, outline, inward * 25, B)
        tb = (2350 - Z_RB) / cos(lean)
        tt = min(t_top(70), t_top(W - 70)) - 90
        cutp = Part()
        slab(cutp, [q - inward * 30 for q in (P(70, tb), P(W - 70, tb), P(W - 70, tt), P(70, tt))], inward * 90, B)
        p.merge_mesh(boolean_diff(plate, cutp), m=B)
        # top-hung window (hinge along its top edge, bottom swings into the cab)
        a0, a1, t0, t1 = 67.0, W - 67.0, tb - 3, tt + 3
        hinge = P((a0 + a1) / 2, t1) + inward * 12.5
        Xl = e1.copy()
        Zl = (Hd - e1 * e1.dot(Hd)).normalized()
        Yl = Zl.cross(Xl)
        R3 = Matrix((Xl, Yl, Zl)).transposed()
        Mw = R3.to_4x4()
        Mw.translation = hinge
        pw = Part()
        slab(pw, [q + inward * 9.5 for q in (P(a0 + 15, t0 + 15), P(a1 - 15, t0 + 15), P(a1 - 15, t1 - 15), P(a0 + 15, t1 - 15))],
             inward * 6, GL)
        for quad in ((P(a0, t0), P(a1, t0), P(a1, t0 + 18), P(a0, t0 + 18)), (P(a0, t1 - 18), P(a1, t1 - 18), P(a1, t1), P(a0, t1)),
                     (P(a0, t0), P(a0 + 18, t0), P(a0 + 18, t1), P(a0, t1)), (P(a1 - 18, t0), P(a1, t0), P(a1, t1), P(a1 - 18, t1))):
            slab(pw, [q + inward * 3.5 for q in quad], inward * 18, K)
        bmesh.ops.transform(pw.bm, matrix=Mw.inverted(), verts=pw.bm.verts)
        ob = finish(pw, 'cab_front_window_' + nm, coll=cc)
        ob.matrix_world = Matrix.Translation(hinge / 1000) @ R3.to_4x4()
        # front windows are fixed (user 2026-10-08); kept as a separate object for the WindowProxy/rain
        # wiper: top-mounted pendulum on the outside, rotates about the window normal
        pivot = P(W / 2, tt + 45) - inward * 22
        wZ = Hd.copy()
        wY = -inward
        wX = wY.cross(wZ)
        pp = Part()
        pp.cyl(-26, 10, 22, K, axis='Y', seg=16)
        pp.box(-8, 8, -6, 6, -900, 0, K)
        pp.box(-9, 9, -31, -24, -920, -330, M['rubber'])
        wob = finish(pp, 'wiper_' + nm, coll=cc)
        wob.matrix_world = Matrix.Translation(pivot / 1000) @ Matrix((wX, wY, wZ)).transposed().to_4x4()
        ANIM_PARTS.append(dict(name='wiper_' + nm, object=wob.name, kind='wiper', axis='Y', travel=[-11, 11],
                               pivot_mm=list(pivot), note='CCL RotaryWiperDriverProxy: rotate about local Y (window normal), '
                               'arm hangs along local -Z; maxAngle 22; WiperProxy start/end = empties at the blade ends',
                               dv='Wipers (DVControlType.Wipers / OverridableControlType 16) via WiperControllerProxy'))
        for tag, hh in (('start', -330), ('end', -920)):
            e = bpy.data.objects.new('wiper_%s_%s' % (nm, tag), None)
            e.empty_display_size = 0.03
            cc.objects.link(e)
            e.parent = wob
            e.location = (0, -0.0275, hh / 1000)
        wn = bpy.data.objects.new('window_front_' + nm, None)
        wn.empty_display_type = 'PLAIN_AXES'
        cc.objects.link(wn)
        wn.matrix_world = Matrix.Translation((P(W / 2, (tb + tt) / 2) + inward * 12.5) / 1000) @ \
            Matrix((wX, wY, wZ)).transposed().to_4x4()
        WINDOWS.append(dict(name='window_front_' + nm, object=wn.name,
                            size_m=[round((W - 140) / 1000, 3), round((tt - tb) / 1000, 3)], wipers=['wiper_' + nm]))
    # centre plate between the facets, above the firebox
    plane_u = lambda z: U_CAB_FRONT + D_IN - (z - Z_RB) * tanl
    xs = [-X_IN + 2 * X_IN * k / 20 for k in range(21)]
    cp = [Vector((x, plane_u(z_fb(x) - 20), z_fb(x) - 20)) for x in xs]
    cp += [Vector((x, plane_u(z_roof(abs(x))), z_roof(abs(x)))) for x in reversed(xs)]
    slab(p, cp, Vector((0, -25, 0)), B)
    # lower front closure (under the facets, outboard of the firebox)
    for sx in (1, -1):
        p.box(min(sx * 1000, sx * HW), max(sx * 1000, sx * HW), U_CAB_FRONT - 25, U_CAB_FRONT, Z_FLOOR, Z_RB, B)
        p.box(min(sx * 900, sx * 1000), max(sx * 900, sx * 1000), U_CAB_FRONT - 25, U_CAB_FRONT, 1990, Z_RB, B)
        p.box(min(sx * 600, sx * 1000), max(sx * 600, sx * 1000), U_CAB_FRONT - 25, U_CAB_FRONT, 1690, 1995, B)
    # roof (arched shell), extended forward as a visor over the front windows
    def roof_sec(x0, x1, bottom=0, top=22):
        # Keep the original roof's cross-section sampling, adding opening edges.
        samples = [-(HW + 35) + 2 * (HW + 35) * i / 32 for i in range(33)]
        samples += [sx * (HW + 35 - 250 + 250*sin(pi/2*i/12)) for sx in (-1, 1) for i in range(13)]
        xs_ = sorted(set([x0, x1] + [x for x in samples if x0 < x < x1]))
        outer = [(x, z_roof(min(abs(x), HW)) + top) for x in xs_]
        inner = [(x, z_roof(min(abs(x), HW)) + bottom) for x in reversed(xs_)]
        return outer + inner
    roof_front = U_CAB_FRONT + D_IN - (CAB_ROOF - Z_RB) * tanl + 120
    # 860 x 850 mm clear aperture beneath the 940 x 930 mm moving hatch.
    # Four closed shell sections leave a real through-hole, including underside.
    for u0, u1, x0, x1 in (
            (U_CAB_REAR - 50, -4050, -HW - 35, HW + 35),
            (-3200, roof_front, -HW - 35, HW + 35),
            (-4050, -3200, -HW - 35, -430),
            (-4050, -3200, 430, HW + 35)):
        sec = roof_sec(x0, x1)
        # Rounded plan corners on the visor (250 mm) and rear drip edge (30 mm).
        # Map only the roof endpoints: the hatch aperture and its seating stay put.
        def edge_u(u, x):
            rad = 250 if abs(u - roof_front) < .01 else 30 if abs(u - (U_CAB_REAR - 50)) < .01 else 0
            d = max(0, abs(x) - (HW + 35 - rad))
            retreat = rad - sqrt(max(0, rad*rad - d*d)) if rad else 0
            return u - retreat if u == roof_front else u + retreat
        a = p.ring([(x, edge_u(u0, x), z) for x, z in sec])
        b = p.ring([(x, edge_u(u1, x), z) for x, z in sec])
        faces = p.bridge(a, b) + [p.bm.faces.new(list(reversed(a))), p.bm.faces.new(b)]
        for f in faces:
            f.material_index = B
    # Curved 17 mm rim, extending into the cab to finish the cut edge.
    # Its top sits 2 mm below the closed hatch underside (roof + 26 mm).
    for u0, u1, x0, x1 in (
            (-4067, -4050, -447, 447), (-3200, -3183, -447, 447),
            (-4050, -3200, -447, -430), (-4050, -3200, 430, 447)):
        sec = roof_sec(x0, x1, -18, 24)
        p.loft([(u0, sec), (u1, sec)], B)
    # floor + wheel splasher boxes (seat bases)
    p.box(-650, 650, U_CAB_REAR, U_BACKHEAD + 40, Z_FLOOR - 40, Z_FLOOR, DK)
    for sx in (1, -1):
        p.box(min(sx * 620, sx * (HW - 25)), max(sx * 620, sx * (HW - 25)), U_CAB_REAR, -3440, Z_FLOOR - 40, Z_FLOOR, DK)
        # curved splasher over the trailing coupled wheel + coupling rod (fender + inner wall)
        ua, za = -2578.0, 940.0
        a0_ = asin((Z_FLOOR - 40 - za) / 1035.0)
        ah = a0_  # closed hood meets the floor; rods remain outboard of the enclosure
        hood = arc_pts(ua, za, 1035, ah, pi - ah, 24) + list(reversed(arc_pts(ua, za, 1010, ah + 0.01, pi - ah - 0.01, 24)))
        p.prism(hood, min(sx * 625, sx * 1000), max(sx * 625, sx * 1000), B)
        wall = arc_pts(ua, za, 1012, a0_, pi - a0_, 24)
        p.prism(wall, min(sx * 625, sx * 645), max(sx * 625, sx * 645), B)
        p.prism(wall, min(sx * 980, sx * 1000), max(sx * 980, sx * 1000), B)
        # Interior side closure behind the exterior wheel relief, excluding door opening.
        for u0, u1 in ((U_CAB_REAR, -4740), (-4130, -2770)):
            p.box(min(sx*(HW-32),sx*(HW-24)), max(sx*(HW-32),sx*(HW-24)), u0,u1,Z_FLOOR-40,2481,B)
        # Continue the inner liner ahead of the backhead to meet the front facet.
        p.prism([(-2770,Z_FLOOR-40),(U_CAB_FRONT,Z_FLOOR-40),(U_CAB_FRONT,Z_RB),
                 (-2060,2481),(-2770,2481)],min(sx*(HW-32),sx*(HW-24)),max(sx*(HW-32),sx*(HW-24)),B)
        p.box(min(sx * 1000, sx * (HW - 25)), max(sx * 1000, sx * (HW - 25)), -3460, U_CAB_FRONT, Z_FLOOR - 40, Z_FLOOR, DK)
    # rear wall: gangway door to the tender + two lookout windows (no source drawing: own design)
    UR = U_CAB_REAR
    xs_r = [-(HW - 25) + 2 * (HW - 25) * k / 24 for k in range(25)]
    rw = [(-(HW - 25), Z_FLOOR - 40)] + [(x, z_roof(abs(x)) + 2) for x in xs_r] + [((HW - 25), Z_FLOOR - 40)]
    wall = Part()
    wall.loft([(UR, rw), (UR + 25, rw)], B)
    cut = Part()
    drw = [(x, z) for x, z in rect_section(3300 - 1398, 660, 0, r=90, n=4)]
    cut.loft([(UR - 20, [(x, z + (1398 + 3300) / 2) for x, z in drw]), (UR + 45, [(x, z + (1398 + 3300) / 2) for x, z in drw])], B)
    p.merge_mesh(boolean_diff(wall, cut), m=B)
    ob = finish(p, 'cab_shell', bevel=0, coll=cc)
    # interior faces cream: faces inside the cab whose normal points into the cab
    ob.data.materials.append(M['interior_mat'])
    mi = len(ob.data.materials) - 1
    for pg in ob.data.polygons:
        c, n_ = pg.center * 1000, pg.normal
        if not (U_CAB_REAR - 60 < c.y < U_CAB_FRONT + D_IN + 10 and abs(c.x) < HW + 40 and Z_FLOOR + 5 < c.z < CAB_ROOF + 60):
            continue
        if ob.data.materials[pg.material_index].name in ('glass', 'paint_orange', 'steel_bright', 'paint_black'):
            continue
        side = abs(c.x) > HW - 60 and n_.x * (1 if c.x > 0 else -1) < -0.5
        roof = c.z > CAB_EAVE - 20 and n_.z < -0.4
        front = c.y > -2700 and n_.y < -0.3 and c.z > Z_RB - 10
        rear = c.y < U_CAB_REAR + 40 and n_.y > 0.5
        if side or roof or front or rear:
            pg.material_index = mi
    out['cab'] = ob

    # gangway door (hinged on the driver's side, opens into the cab) -------------------
    p = Part()
    dw = [(x + 328, z + (1404 + 3294) / 2) for x, z in rect_section(3294 - 1404, 654, 0, r=85, n=4)]
    dp = Part()
    dp.loft([(-27, dw), (-3, dw)], B)
    p.loft([(-27, dw), (-3, dw)], B)
    p.box(560, 600, -3, 45, 2080, 2120, BR)                   # inside handle
    p.box(560, 600, -60, -27, 2080, 2120, BR)                 # outside handle
    for zz in (1650, 3050):
        p.cyl(zz - 70, zz + 70, 12, K, axis='Z', seg=10)      # hinges
    ob = finish(p, 'cab_rear_door', coll=cc)
    ob.location = (-0.324, (U_CAB_REAR + 28) / 1000, 0)
    ANIM_PARTS.append(dict(name='rear_door', object=ob.name, kind='door', axis='Z', travel=[0, 100],
                           pivot_mm=[-324, U_CAB_REAR + 28, 0], note='gangway door to the tender; hinged driver side, opens into the cab',
                           dv='U04: Puller/lever SimControl + LoadAnimations clip (door)'))
    # rear-wall fittings: electrical cabinet behind the driver, extinguisher, toolbox, coat hooks + jacket
    g = Part()
    UI = U_CAB_REAR + 25                                       # inner face of the rear wall
    # fire extinguisher on its bracket, fireman's side of the door
    E = Matrix.Translation((470, UI + 95, 0))
    g.lathe([(1500, 0.1), (1500, 70), (1520, 75), (1930, 75), (1980, 55), (2000, 30), (2000, 0.1)], M['red'], axis='Z', seg=24, M=E)
    g.cyl(2000, 2060, 22, K, axis='Z', seg=12, M=E)
    g.box(-15, 15, -60, 60, 2055, 2075, K, M=E)               # lever handle
    g.lathe([(1780, 78), (1810, 78), (1810, 73), (1780, 73)], K, axis='Z', seg=24, closed=True, M=E)   # strap
    g.box(440, 500, UI, UI + 20, 1760, 1830, K)               # bracket
    g.cyl(1600, 2040, 9, K, axis='Z', seg=8, M=Matrix.Translation((548, UI + 95, 0)))   # hose
    # toolbox on a shelf
    g.box(650, 1180, UI, UI + 300, 1700, 1725, K)
    for x in (680, 1150):
        g.prism([(UI, 1550), (UI + 20, 1550), (UI + 280, 1700), (UI, 1700)], x - 10, x + 10, K)
    g.box(700, 1130, UI + 60, UI + 260, 1725, 1930, M['red'])
    g.box(698, 1132, UI + 58, UI + 262, 1880, 1888, K)        # lid line
    g.box(860, 970, UI + 150, UI + 170, 1930, 1965, K)        # handle
    # Raise only the hook rail; preserve the folded seat/jacket form and toolbox below.
    hook_lift = 650
    g.box(650, 1150, UI, UI + 22, 2470 + hook_lift, 2530 + hook_lift, M['wood'])
    for x in (720, 900, 1080):
        g.cyl(UI + 22, UI + 90, 9, BR, axis='Y', seg=8, M=Matrix.Translation((x, 0, 2500 + hook_lift)))
        g.cyl(2500 + hook_lift, 2540 + hook_lift, 9, BR, axis='Z', seg=8, M=Matrix.Translation((x, UI + 85, 0)))
    secs = []
    for i, (z, w, d) in enumerate(((2470, 110, 40), (2440, 420, 110), (2380, 440, 130), (2200, 400, 125), (2000, 390, 110), (1965, 380, 90))):
        secs.append((z, [(900 + x, UI + 95 + y) for x, y in rect_section(d, w, 0, r=min(35, d / 2 - 1), n=3)]))
    g.loft(list(reversed(secs)), M['cloth'], axis='Z')
    out['rear_fittings'] = finish(g, 'cab_rear_fittings', coll=cc)

    # sliding rear side panes (slide forward behind the fixed pane) -------------------
    for sx, nm in ((1, 'R'), (-1, 'L')):
        pw = Part()
        wl, wh = 4052 - 3480, 3137 - 2490
        pw.box(-3, 3, -wl / 2 + 15, wl / 2 - 15, -wh / 2 + 15, wh / 2 - 15, GL)
        for (y0_, y1_, z0_, z1_) in ((-wl / 2, wl / 2, -wh / 2, -wh / 2 + 18), (-wl / 2, wl / 2, wh / 2 - 18, wh / 2),
                                     (-wl / 2, -wl / 2 + 18, -wh / 2, wh / 2), (wl / 2 - 18, wl / 2, -wh / 2, wh / 2)):
            pw.box(-7, 7, y0_, y1_, z0_, z1_, K)
        pw.box(min(-14 * sx, -7 * sx), max(-14 * sx, -7 * sx), -wl / 2 + 30, -wl / 2 + 60, -40, 40, BR)   # finger pull (inside)
        ob = finish(pw, 'cab_side_window_' + nm, coll=cc)
        ob.location = (sx * (HW - 33) / 1000, -(3480 + 4052) / 2000, (2490 + 3137) / 2000)
        ANIM_PARTS.append(dict(name='side_window_' + nm, object=ob.name, kind='window_slide', axis='Y', travel=[0, 560],
                               pivot_mm=[sx * (HW - 33), -(3480 + 4052) / 2, (2490 + 3137) / 2],
                               note='slides forward (mm) behind the fixed front pane',
                               dv='U04: Puller SimControl + LoadAnimations clip'))

    # door (right + left), hinged at front edge; origin at hinge
    for sx, nm in ((1, 'R'), (-1, 'L')):
        p = Part()
        dpts = [(x + (4130 - 4740) / 2, z + (1223 + 3100) / 2) for x, z in rect_section(3100 - 1223 - 4, 4740 - 4130 - 4, 0, r=76, n=4)]
        dp = Part()
        dp.prism([(y - 2, z) for y, z in dpts], -29 * sx - 0.0 if False else min(-5 * sx, -29 * sx), max(-5 * sx, -29 * sx), B)
        wc = Part()
        wcu = 4130 - (4242 + 4628) / 2          # door window centre, local (=-305)
        wc.prism([(x + wcu, z + (2531 + 3011) / 2) for x, z in rect_section(3011 - 2531, 4628 - 4242, 0, r=50, n=3)], -60, 60, B)
        p.merge_mesh(boolean_diff(dp, wc), m=B)
        p.box(min(-40 * sx, 6 * sx), max(-40 * sx, 6 * sx), -585, -545, 2000, 2050, BR)      # handle
        p.box(min(-5 * sx, -3 * sx), max(-5 * sx, -3 * sx), -612, -14, stripe_z(0) - 36, stripe_z(0) + 36, OR)
        for zz in (1500, 2800):                                                               # exposed hinges
            p.cyl(zz - 60, zz + 60, 12, K, axis='Z', seg=10)
        ob = finish(p, 'cab_door_' + nm, coll=cc, mirror=False)
        ob.location = (sx * (HW + 5) / 1000, -4128 / 1000, 0)
        out['door_' + nm] = ob
        ANIM_PARTS.append(dict(name='door_' + nm, object=ob.name, kind='door', axis='Z', travel=[0, sx * 90],
                               pivot_mm=[sx * (HW + 5), -4128, 0], note='hinged on the outer face at the front edge, opens outward',
                               dv='U04: Puller/lever SimControl + LoadAnimations clip (door)'))
        # drop window in the door (child of the door)
        gp = Part()
        gp.prism([(x, z) for x, z in rect_section(3015 - 2527, 4632 - 4238, 0, r=45, n=3)], -3, 3, GL)
        g = finish(gp, 'cab_door_window_' + nm, coll=cc)
        g.parent = ob
        g.location = (-17 * sx / 1000, (wcu - 2) / 1000, (2531 + 3011) / 2000)
    # roof hatch, hinged at its front edge
    ZH = CAB_ROOF + 22 + 30
    # Two visible friction-hinge housings: fixed roof feet and end caps,
    # with the central barrels and leaves travelling with the panel below.
    # These are prototype-design hardware, not a claim about an original drawing.
    fixed_hinges = Part()
    for hx in (-380, 380):
        fixed_hinges.box(hx - 48, hx + 48, -3158, -3090,
                         z_roof(hx) + 18, z_roof(hx) + 24, K)
        for dx in (-36, 36):
            fixed_hinges.box(hx + dx - 8, hx + dx + 8, -3158, -3110,
                             z_roof(hx) + 25, ZH, K)
            fixed_hinges.cyl(hx + dx - 8, hx + dx + 8, 12, BR, seg=20,
                             M=Matrix.Translation((0, -3150, ZH)))
        # Hex-headed friction adjustment at the outboard cap.
        fixed_hinges.cyl(hx + 44, hx + 53, 14, K, seg=6,
                         M=Matrix.Translation((0, -3150, ZH)))
        # Compact stop bosses beside the hinge leaf at its 25-degree limit.
        fixed_hinges.box(hx + 27, hx + 34, -3228, -3150, ZH + 18, ZH + 32, K)
        fixed_hinges.box(hx + 18, hx + 34, -80, -65, -6, 0, K,
                         M=Matrix.Translation((0, -3150, ZH)) @ Matrix.Rotation(radians(-25), 4, 'X'))
    finish(fixed_hinges, 'roof_hatch_hinges', coll=cc)
    p = Part()
    xs = [-470 + 940 * i / 16 for i in range(17)]
    sec = [(x, z_roof(x) + 22 + 30) for x in xs] + [(x, z_roof(x) + 22 + 4) for x in reversed(xs)]
    p.loft([(-940, [(x, z - ZH) for x, z in sec]), (-10, [(x, z - ZH) for x, z in sec])], B)
    for hx in (-380, 380):
        p.cyl(hx - 26, hx + 26, 9, K, seg=24)
        p.box(hx - 24, hx + 24, -80, -8, -26, -6, K)
    ob = finish(p, 'roof_hatch', coll=cc)
    ob.location = (0, -3150 / 1000, ZH / 1000)
    out['hatch'] = ob
    ANIM_PARTS.append(dict(name='roof_hatch', object=ob.name, kind='hatch', axis='X', travel=[0, -25],
                           pivot_mm=[0, -3150, CAB_ROOF + 52], note='front friction hinges with stops; rear lifts to 25 degrees',
                           dv='U04: Puller SimControl + LoadAnimations clip (hatch)'))
    return out


ANIM_PARTS = []
WINDOWS = []
LAMPS = []
