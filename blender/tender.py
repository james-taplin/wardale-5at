"""5AT oil tender: monocoque body (oil + water + well tank), two 4-wheel bogies, front vestibule with handbrake,
oil filler doors, battery compartment in the well, water filler lids, yellow rear end with white/red lamps.
Same frame as the engine (u = Blender Y, + forward, mm; z up from rail top). Profile from the Wikipedia elevation
drawing at 7.72 mm/px (reference/elevation.png); capacities from the wiki/paper (45,000 L water, 7 t light oil,
80 t loaded, 4 axles). Everything not on the drawing is own design (no plan, front or rear views exist)."""
from math import sin, cos, pi, radians, sqrt, asin, atan2
import bpy
import bmesh
from mathutils import Matrix, Vector
from geo import Part, finish, rect_section, arc_pts, boolean_diff

# ---------------------------------------------------------------- key numbers (D = drawing, P = paper, O = own)
HW = 1300.0                          # body half width = engine (O)
U_TF, U_TR = -5172.0, -14228.0       # body front / rear faces (D)
Z_CROWN = 3736.0                     # tank top (D)
Z_DECK = 3003.0                      # rear deck (D)
U_S0, U_S1 = -11248.0, -12330.0      # S-curve from tank top down to the rear deck (D)
Z_SOLE = 1150.0                      # body underside over the bogies (D)
Z_WELL = 220.0                       # well-tank bottom between the bogies (D 200; raised for clearance)
U_CHAMF0, U_CHAMF1, Z_REAR_LOW = -13540.0, -14100.0, 1000.0   # rear lower skirt drops over the buffer beam (D)
R_WHEEL = 525.0                      # 1050 mm wheels (D)
WB = 1845.0                          # bogie wheelbase (D)
U_PIV = (-6766.0, -12159.0)          # bogie pivots (D)
R_ARCH = 820.0                       # well walls curve round the inner wheels (D)
WRAP = 260.0                         # yellow wraps this far round the rear corners (O, like the nose)
U_VEST = -6100.0                     # deeper vestibule leaves space to climb inside (O)
VEST_HW, VEST_TOP, Z_FLOOR = 420.0, Z_CROWN+100.0, 1400.0
Z_BUF = 1004.0                       # buffer/coupler height = engine (D 1003)

LAMPS = []
ANIM = []
CONTROLS = []
INFO = {}


def axles():
    return [U_PIV[0] + WB / 2, U_PIV[0] - WB / 2, U_PIV[1] + WB / 2, U_PIV[1] - WB / 2]


def z_top(u):
    if u >= U_S0:
        return Z_CROWN
    if u <= U_S1:
        return Z_DECK
    t = (U_S0 - u) / (U_S0 - U_S1)
    w = t * t * (3 - 2 * t)
    return Z_CROWN + (Z_DECK - Z_CROWN) * w


def z_bot(u):
    a1, a2 = axles()[1], axles()[2]                   # inner axles of the two bogies
    dz = sqrt(R_ARCH ** 2 - (Z_SOLE - R_WHEEL) ** 2)   # where the arch leaves the underside
    if u > a1 - dz:
        return Z_SOLE
    if u >= a1 - R_ARCH:
        return R_WHEEL + sqrt(max(0.0, R_ARCH ** 2 - (u - a1) ** 2))
    if u > a2 + R_ARCH:
        return Z_WELL
    if u >= a2 + dz:
        return R_WHEEL + sqrt(max(0.0, R_ARCH ** 2 - (u - a2) ** 2))
    if u > U_CHAMF0:
        return Z_SOLE
    if u > U_CHAMF1:
        return Z_SOLE + (Z_REAR_LOW - Z_SOLE) * (U_CHAMF0 - u) / (U_CHAMF0 - U_CHAMF1)
    return Z_REAR_LOW


def section(zb, zt, nt=12, hw=HW):
    rc = min(320.0, 0.45 * (zt - zb))
    rb = min(40.0, 0.3 * (zt - zb))
    pts = []
    for cx, cz, r, a0, n in ((-hw + rb, zb + rb, rb, pi, 2), (hw - rb, zb + rb, rb, 1.5 * pi, 2),
                             (hw - rc, zt - rc, rc, 0.0, nt), (-hw + rc, zt - rc, rc, 0.5 * pi, nt)):
        for i in range(n + 1):
            a = a0 + 0.5 * pi * i / n
            pts.append((cx + r * cos(a), cz + r * sin(a)))
    return pts


def stations():
    a = axles()
    dz = sqrt(R_ARCH ** 2 - (Z_SOLE - R_WHEEL) ** 2)
    us = {U_TF, U_TR, U_TR + WRAP, U_CHAMF0, U_CHAMF1, U_S0, U_S1}
    us |= {U_TF - 130, U_TF - 1000, -6900, -10000}                    # few: the sides are flat
    us |= {U_TF-300+300*sin(pi/2*i/18) for i in range(19)}
    for ac, sgn in ((a[1], -1), (a[2], 1)):
        for i in range(9):                                       # arch, sampled by angle
            ang = (Z_SOLE - R_WHEEL) / R_ARCH
            th = (pi / 2 - (pi / 2 - asin(ang)) * (1 - i / 8))
            us.add(ac + sgn * R_ARCH * cos(th))
        us.add(ac + sgn * dz)
    w0, w1 = a[1] - R_ARCH, a[2] + R_ARCH
    us |= {w0, w0 - 1.0, w1, w1 + 1.0}                           # vertical well walls
    us |= {U_S0 + (U_S1 - U_S0) * i / 10 for i in range(11)}
    us = sorted(u for u in us if U_TR <= u <= U_TF)
    out = []
    for u in us:                                                  # wall stations: z_bot is discontinuous there
        if abs(u - w0) < 0.01:
            out.append((u, R_WHEEL))
        elif abs(u - (w0 - 1.0)) < 0.01 or abs(u - (w1 + 1.0)) < 0.01:
            out.append((u, Z_WELL))
        elif abs(u - w1) < 0.01:
            out.append((u, R_WHEEL))
        else:
            out.append((u, z_bot(u)))
    return out


def build(COLL, M):
    B, Y, K, BR, DK, OR, GL = M['blue'], M['yellow'], M['black'], M['bright'], M['dark'], M['orange'], M['glass']
    G_, RED, RUB, TYRE, WHT = M['grey'], M['red'], M['rubber'], M['tyre'], M['white']
    if 'tender' not in COLL:
        c = bpy.data.collections.new('tender')
        bpy.context.scene.collection.children.link(c)
        COLL['tender'] = c
    ct = COLL['tender']
    out = {}

    # ---------------------------------------------------------- body shell (one loft) + cut-outs
    shell = Part()
    st = stations()
    def front_width(u):
        t=max(0,min(1,(u-(U_TF-300))/300))
        return HW-300+300*sqrt(max(0,1-t*t))
    shell.loft([(u, section(zb, z_top(u), hw=front_width(u))) for u, zb in st], B)
    # Own-design radiused end returns, before cutting functional pockets. Round
    # just the cap perimeters, not the running-gear or service-door interfaces.
    end_edges = [e for e in shell.bm.edges if any(all(abs(v.co.y-u) < .01 for v in e.verts)
                                                  for u in (U_TF, U_TR))]
    bmesh.ops.bevel(shell.bm, geom=end_edges, offset=75, segments=6, affect='EDGES',
                    profile=.5, clamp_overlap=True)
    cut = Part()
    cut.box(-VEST_HW, VEST_HW, U_VEST, U_TF + 50, Z_FLOOR, VEST_TOP, B)                     # front vestibule
    for sx in (1, -1):                                                                     # oil filler pockets
        x0, x1 = (HW - 140, HW + 20) if sx > 0 else (-HW - 20, -HW + 140)
        cut.box(x0, x1, -6200, -5600, 1445, 1680, B)
        # One recessed electrical service bay per side.
        x0, x1 = sorted((sx * (HW - 300), sx * (HW + 20)))
        cut.box(x0, x1, -9425, -8700, 350, 985, B)
    p = Part()
    p.merge_mesh(boolean_diff(shell, cut), m=B)
    # paint: yellow rear face + corner wrap (like the engine's nose); vestibule inside cream
    bm = p.bm
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        c = f.calc_center_median()
        n = f.normal
        if c.y < U_TR + WRAP - 1 and n.z < 0.6:
            f.material_index = Y
        elif abs(c.x) < VEST_HW + 1 and U_VEST - 1 < c.y < U_TF - 1 and Z_FLOOR - 1 < c.z < VEST_TOP + 1:
            f.material_index = M['interior']
        elif abs(c.x) > HW - 141 and abs(c.x) < HW - 1 and -6201 < c.y < -5599 and 1444 < c.z < 1681:
            f.material_index = K
    # side detail: valance-line beads, the engine's orange stripe carried through to the yellow, panel bead
    for sx in (1, -1):
        def skin(z0, z1, m, t):
            x0, x1 = (HW - 1, HW + t) if sx > 0 else (-HW - t, -HW + 1)
            p.box(x0, x1, U_TR + WRAP, U_TF - 300, z0, z1, m)
        skin(2110 - 36, 2110 + 36, OR, 3)
        for zb_ in (2038, 2223, 2532):
            skin(zb_ - 8, zb_ + 8, B, 6)
    # front buffer beam + drawbar + fall plate
    p.loft([(u,[(x,z+(820+Z_SOLE+1)/2) for x,z in rect_section(Z_SOLE+1-820,2*front_width(u),r=45,n=6)])
            for u in (U_TF-130,U_TF-80,U_TF-30,U_TF)],K)
    p.box(-60, 60, U_TF, -5062, Z_BUF - 40, Z_BUF + 40, DK)                                  # drawbar to the engine
    p.cyl(Z_BUF - 70, Z_BUF + 70, 30, BR, axis='Z', seg=12, M=Matrix.Translation((0, -5100, 0)))   # drawbar pin
    p.box(-340, 340, U_TF, -5012, Z_FLOOR - 10, Z_FLOOR, DK)                                  # fall plate
    for xx in (-300, 300):
        p.cyl(xx - 25, xx + 25, 16, K, seg=10, M=Matrix.Translation((0, U_TF + 5, Z_FLOOR - 18)))   # its hinges
    for xx, m in ((-760, DK), (760, DK), (-560, RED), (560, K)):                              # water / oil / air couplings
        p.cyl(U_TF - 10, U_TF + 70, 45, m, axis='Y', seg=12, M=Matrix.Translation((xx, 0, 980)))
        p.cyl(U_TF + 70, U_TF + 85, 62, BR, axis='Y', seg=12, M=Matrix.Translation((xx, 0, 980)))
    p.box(980, 1180, U_TF - 10, U_TF + 60, 1020, 1120, K)                                     # battery jumper socket
    # No decorative jumper pin: native CCL connectors supply the working hardware.
    # rear buffer beam (yellow), buffers, drawhook, steps
    UB = U_TR - 110
    beam = [(x, z + 1010) for x, z in rect_section(500, 2*HW, r=55, n=8)]
    p.loft([(UB, beam), (U_TR + 1, beam)], Y)
    for bx in (-863, 863):
        prof = [(6700, 125), (7090, 110), (7090, 72), (7205, 72), (7205, 205), (7250, 215), (7250, 0.1), (6700, 0.1)]
        p.lathe([(UB - (a - 6700), r) for a, r in prof], K, axis='Y', seg=20, closed=True,
                M=Matrix.Translation((bx, 0, Z_BUF)))
    p.box(-45, 45, UB - 120, UB, Z_BUF - 50, Z_BUF + 50, K)                                   # drawhook
    p.cyl(-45, 45, 35, K, seg=12, M=Matrix.Translation((0, UB - 150, Z_BUF - 20)))
    # Side-facing rear ladders clear the buffers and rear lamps through the
    # whole climb. Rear-facing ladders put the buffer head in the player's path.
    for sx in (-1,1):
        x0,x1=sorted((sx*1240,sx*1570))
        p.box(x0,x1,-14050,-13540,430,460,K)
        for uu in (-14020,-13570):
            p.cyl(430,Z_DECK+300,16,BR,axis='Z',seg=10,M=Matrix.Translation((sx*1360,uu,0)))
            # Smooth return onto the top, to be held while stepping off.
            for i in range(12):
                a0=pi*i/12; a1=pi*(i+1)/12
                v0=Vector((sx*(1200+160*cos(a0)),uu,Z_DECK+300+160*sin(a0)))
                v1=Vector((sx*(1200+160*cos(a1)),uu,Z_DECK+300+160*sin(a1)))
                d=v1-v0
                pose=Matrix.Translation(v0)@d.to_track_quat('Z','Y').to_matrix().to_4x4()
                p.cyl(0,d.length+1,16,BR,axis='Z',seg=10,M=pose)
            p.cyl(Z_DECK+18,Z_DECK+300,16,BR,axis='Z',seg=10,M=Matrix.Translation((sx*1040,uu,0)))
            for zz in (800,1700,Z_DECK-100):
                p.cyl(min(sx*1290,sx*1360),max(sx*1290,sx*1360),10,BR,seg=8,M=Matrix.Translation((0,uu,zz)))
        for zz in range(760,int(Z_DECK)-100,300):
            p.cyl(-14020,-13570,14,BR,axis='Y',seg=8,M=Matrix.Translation((sx*1360,0,zz)))
        x0,x1=sorted((sx*980,sx*1450))
        p.box(x0,x1,-14050,-13540,Z_DECK+2,Z_DECK+18,DK)
    # Front access is INSIDE the vestibule, away from the cab/tender pinch gap.
    # The open well continues through the roof, so the player can step onto it.
    for uu in (-5970,-5510):
        p.cyl(Z_FLOOR+100,Z_CROWN+250,16,BR,axis='Z',seg=10,M=Matrix.Translation((-375,uu,0)))
        p.cyl(-540,-375,16,BR,seg=10,M=Matrix.Translation((0,uu,Z_CROWN+250)))
        for zz in (1550,2450,3450):
            p.cyl(-VEST_HW,-375,10,BR,seg=8,M=Matrix.Translation((0,uu,zz)))
    for zz in range(1660,int(Z_CROWN)-100,300):
        p.cyl(-5970,-5510,14,BR,axis='Y',seg=8,M=Matrix.Translation((-375,0,zz)))
    # tank top: oil manhole, tank vents, GSM-R / ERTMS antenna (wiki: ERTMS kit could live on the tender)
    p.lathe([(Z_CROWN - 5, 300), (Z_CROWN + 45, 300), (Z_CROWN + 45, 280), (Z_CROWN - 5, 280)], K, axis='Z', seg=20,
            closed=True, M=Matrix.Translation((0, -6650, 0)))
    p.lathe([(Z_CROWN + 45, 285), (Z_CROWN + 70, 260), (Z_CROWN + 85, 150), (Z_CROWN + 88, 0.1)], K, axis='Z', seg=20,
            closed=False, M=Matrix.Translation((0, -6650, 0)))
    for k in range(6):
        a = 2 * pi * k / 6
        p.cyl(Z_CROWN + 40, Z_CROWN + 62, 14, BR, axis='Z', seg=8, M=Matrix.Translation((290 * cos(a), -6650 + 290 * sin(a), 0)))
    for xx, uu in ((650, -6900), (-650, -6900), (0, -10700)):
        p.cyl(Z_CROWN - 5, Z_CROWN + 260, 40, K, axis='Z', seg=12, M=Matrix.Translation((xx, uu, 0)))
        p.lathe([(Z_CROWN + 250, 0.1), (Z_CROWN + 250, 95), (Z_CROWN + 300, 70), (Z_CROWN + 315, 0.1)], K, axis='Z', seg=16,
                closed=True, M=Matrix.Translation((xx, uu, 0)))
    fin = [(-9450, Z_CROWN - 2), (-9150, Z_CROWN - 2), (-9230, Z_CROWN + 130), (-9330, Z_CROWN + 130)]
    p.prism(fin, -20, 20, DK)
    p.box(-120, 120, -9480, -9120, Z_CROWN - 3, Z_CROWN + 12, DK)
    # water filler coaming on the rear deck (lids are separate, openable)
    UW0, UW1 = -12450.0, -13650.0
    p.box(-350, 350, UW1, UW0, Z_DECK - 5, Z_DECK + 185, K)
    p.box(-330, 330, UW1 + 20, UW0 - 20, Z_DECK + 185, Z_DECK + 186, M['water'])
    # walkway plate from the ladder to the filler
    p.box(560, 1060, UW1, U_TR + 40, Z_DECK - 3, Z_DECK + 12, DK)
    # eurobalise antenna under the well
    p.box(-260, 260, -9650, -9150, Z_WELL - 70, Z_WELL + 1, DK)
    out['body'] = finish(p, 'tender_body', bevel=0, coll=ct)

    # ---------------------------------------------------------- doors, lids, battery compartment
    # oil filler doors (both sides), hinged on their front edge, open 100 deg outward; filler neck in the pocket
    q = Part()
    for sx in (1, -1):
        q.cyl(min(sx * (HW - 140), sx * (HW - 60)), max(sx * (HW - 140), sx * (HW - 60)), 55, DK, seg=16,
              M=Matrix.Translation((0, -5900, 1560)))
        q.cyl(min(sx * (HW - 60), sx * (HW - 40)), max(sx * (HW - 60), sx * (HW - 40)), 70, RED, seg=16,
              M=Matrix.Translation((0, -5900, 1560)))                                           # cap
    out['oil_neck'] = finish(q, 'tender_oil_filler_necks', coll=ct)
    for sx, nm in ((1, 'R'), (-1, 'L')):
        d = Part()
        prof = [(x, z) for x, z in rect_section(286, 656, 0, r=40, n=3)]
        x0, x1 = (1, 7) if sx > 0 else (-7, -1)
        sec = [(u, z) for u, z in prof]
        a = d.ring([(x0, -u - 328, z) for u, z in sec])
        b = d.ring([(x1, -u - 328, z) for u, z in sec])
        fs = d.bridge(a, b)
        fs.append(d.bm.faces.new(list(reversed(a))))
        fs.append(d.bm.faces.new(b))
        for f in fs:
            f.material_index = B
        hx0, hx1 = (6, 20) if sx > 0 else (-20, -6)
        d.box(hx0, hx1, -460, -200, -8, 8, K)                                                   # pull slot (drawn)
        d.cyl(min(sx * 6, sx * 14), max(sx * 6, sx * 14), 9, K, seg=8, M=Matrix.Translation((0, 0, 100)))   # hinge knuckles
        d.cyl(min(sx * 6, sx * 14), max(sx * 6, sx * 14), 9, K, seg=8, M=Matrix.Translation((0, 0, -100)))
        ob = finish(d, 'tender_oil_door_' + nm, coll=ct)
        ob.location = (sx * HW / 1000, -5573 / 1000, 1563 / 1000)
        ANIM.append(dict(name='oil_door_' + nm, object=ob.name, kind='door', axis='Z', travel=[0, 100 * sx],
                         pivot_mm=[sx * HW, -5573, 1563], note='oil filler door (drawn panel); DV diesel fuel socket goes '
                         'in the pocket behind it (empty tender_oil_socket_%s)' % nm,
                         dv='U04: Puller + LoadAnimations clip (door)'))
        e = bpy.data.objects.new('tender_oil_socket_' + nm, None)
        ct.objects.link(e)
        e.location = (sx * (HW - 40) / 1000, -5.9, 1.56)
    # Battery compartment: one hinged charging-access door on each side.
    # A flush latch replaces the decorative fixed hasp/padlock across the joint.
    for sx, side in ((1, 'R'), (-1, 'L')):
        x0, x1 = sorted((sx * (HW - 1), sx * (HW + 8)))
        xo0, xo1 = sorted((sx * (HW + 8), sx * (HW + 16)))
        for end, ua, ub in (('F', -8680, -9440),):
            q = Part()
            q.box(x0, x1, ub, ua, 330, 1000, G_)
            for k in range(7):
                zz = 480 + 60 * k
                q.box(xo0, xo1, ub + 120, ua - 120, zz, zz + 22, K)
            hinge_u = ua if end == 'F' else ub
            for zz in (420, 900):
                q.box(xo0, xo1, hinge_u - 30, hinge_u + 30, zz - 30, zz + 30, K)
            latch_u = ub + 75 if end == 'F' else ua - 75
            q.box(xo0, xo1, latch_u - 30, latch_u + 30, 640, 680, BR)
            pivot = Vector((sx * HW, hinge_u, 665))
            bmesh.ops.translate(q.bm, verts=list(q.bm.verts), vec=-pivot)
            ob = finish(q, 'tender_battery_door_' + side + end, coll=ct)
            ob.location = pivot / 1000
            ANIM.append(dict(name='battery_door_' + side + end, object=ob.name, kind='door', axis='Z',
                             travel=[0, sx * (100 if end == 'F' else -100)], pivot_mm=list(pivot),
                             note='native charging socket inside front half of recessed service bay'))
    # Inboard backplates; sockets are fitted by CCL at x +/-1.10 m.
    q = Part()
    for sx in (1, -1):
        x0, x1 = sorted((sx * (HW - 298), sx * (HW - 282)))
        q.box(x0, x1, -9410, -8715, 365, 970, K)
    out['battery_bays'] = finish(q, 'tender_battery_bays', coll=ct)
    # water filler lids, hinged along the right edge of the coaming, open 110 deg
    for k, (u0, u1) in enumerate(((UW0, (UW0 + UW1) / 2), ((UW0 + UW1) / 2, UW1))):
        d = Part()
        d.box(-700, 0, u1 - (u0 + u1) / 2 + 5, u0 - (u0 + u1) / 2 - 5, 0, 18, K)
        d.box(-560, -480, -40, 40, 18, 40, BR)                                                   # handle
        for uu in (-200, 200):
            d.cyl(uu - 60, uu + 60, 14, K, axis='Y', seg=8)
        nm = 'tender_water_lid_' + 'FR'[k]
        ob = finish(d, nm, coll=ct)
        ob.location = (0.35, (u0 + u1) / 2000, (Z_DECK + 188) / 1000)
        ANIM.append(dict(name='water_lid_' + 'FR'[k], object=ob.name, kind='hatch', axis='Y', travel=[0, 110],
                         pivot_mm=[350, (u0 + u1) / 2, Z_DECK + 188], note='water filler lid; water-crane target below',
                         dv='U04: Puller + LoadAnimations clip (hatch)'))

    # ---------------------------------------------------------- front vestibule fittings
    q = Part()
    q.box(-VEST_HW, VEST_HW, U_VEST, U_TF - 2, Z_FLOOR - 15, Z_FLOOR + 5, DK)                    # chequer floor
    hx, hu = 220.0, U_VEST + 200
    q.cyl(Z_FLOOR, Z_FLOOR + 840, 32, K, axis='Z', seg=12, M=Matrix.Translation((hx, hu, 0)))    # handbrake column
    q.cyl(Z_FLOOR, Z_FLOOR + 30, 70, K, axis='Z', seg=16, M=Matrix.Translation((hx, hu, 0)))
    q.box(hx - 25, hx + 25, U_VEST + 1, hu, Z_FLOOR + 600, Z_FLOOR + 660, K)                      # stay to the wall
    # Working master oil shutoff; lower decorative water wheels removed.
    q.cyl(U_VEST,U_VEST+120,28,BR,axis='Y',seg=12,M=Matrix.Translation((-260,0,2150)))
    valve=Part()
    valve.lathe([(0,90),(15,90),(15,78),(0,78)],RED,axis='Y',seg=24,closed=True)
    for a in (0,pi/2):
        valve.box(-80,80,2,13,-8,8,RED,M=Matrix.Rotation(a,4,'Y'))
    vo=finish(valve,'tender_ctl_oil_master',coll=ct)
    vo.location=(-.260,(U_VEST+120)/1000,2.150)
    CONTROLS.append(dict(name='oil_master',object=vo.name,kind='switch',axis='Y',travel=[0,90],
                         pivot_mm=[-260,U_VEST+120,2150],notches=2,interactive=True,
                         dv='fiveATOilMaster.EXT_IN; closed 0, open 1; broadcast to engine burner'))
    q.lathe([(U_VEST, 120), (U_VEST + 50, 120), (U_VEST + 50, 0.1), (U_VEST, 0.1)], BR, axis='Y', seg=24, closed=True,
            M=Matrix.Translation((0, 0, 2750)))                                                  # oil-tank contents gauge
    q.lathe([(U_VEST + 50, 105), (U_VEST + 52, 105), (U_VEST + 52, 0.1)], M['face'], axis='Y', seg=24, closed=False,
            M=Matrix.Translation((0, 0, 2750)))
    q.box(-150,150,U_VEST+1,U_VEST+60,3150,3210,G_)                    # wall lamp, clear of the open climbing exit
    q.box(-130,130,U_VEST+20,U_VEST+62,3135,3150,M['lens'])
    for xx in (-VEST_HW + 1, VEST_HW - 1):                                                       # grab handles at the opening
        sx = 1 if xx > 0 else -1
        q.cyl(Z_FLOOR + 300, Z_FLOOR + 1500, 14, BR, axis='Z', seg=8, M=Matrix.Translation((xx - sx * 60, U_TF - 60, 0)))
        for zz in (Z_FLOOR + 320, Z_FLOOR + 1480):
            q.cyl(min(xx, xx - sx * 60), max(xx, xx - sx * 60), 9, BR, seg=8, M=Matrix.Translation((0, U_TF - 60, zz)))
    out['vestibule'] = finish(q, 'tender_vestibule_fittings', coll=ct)
    # handbrake: DV wheel on a column (interactive)
    w = Part()
    w.lathe([(-12, 170), (12, 170), (12, 150), (-12, 150)], K, axis='Z', seg=32, closed=True, nocap=True)
    w.cyl(-20, 20, 40, K, axis='Z', seg=16)
    for k in range(4):
        a = pi / 2 * k
        w.box(30, 155, -10, 10, -8, 8, K, M=Matrix.Rotation(a, 4, 'Z'))
    w.cyl(10, 110, 14, BR, axis='Z', seg=10, M=Matrix.Translation((140, 0, 0)))                  # spinner knob
    ob = finish(w, 'tender_ctl_handbrake', coll=ct)
    ob.location = (hx / 1000, hu / 1000, (Z_FLOOR + 860) / 1000)
    CONTROLS.append(dict(name='tender_handbrake', object=ob.name, dv='handbrake (HandbrakeControl; tender car; DV wheel, interactive)',
                         kind='wheel', axis='Z', travel=[-170, 170], pivot_mm=[hx, hu, Z_FLOOR + 860],
                         note='horizontal DV wheel on a column in the front vestibule (reach through the cab rear door)',
                         notches=None, interactive=True))

    # ---------------------------------------------------------- rear lamps (white headlamps + white/red twin markers)
    q = Part()
    F = U_TR
    for sx in (1, -1):
        Mh = Matrix.Translation((sx * 520, 0, 1650))
        q.lathe([(F + 60, 165), (F - 40, 165), (F - 55, 150), (F - 55, 128), (F + 60, 128)], BR, axis='Y', seg=32,
                closed=True, M=Mh)
        x0, x1 = sorted((sx * 545, sx * 915))
        q.box(x0, x1, F - 38, F + 10, 1255, 1405, K)
        for xm in (640, 820):
            q.lathe([(F - 38, 68), (F - 48, 68), (F - 48, 60), (F - 38, 60)], BR, axis='Y', seg=20, closed=True,
                    M=Matrix.Translation((sx * xm, 0, 1330)))
    out['lamps'] = finish(q, 'tender_rear_lamps', coll=ct)

    def lens(name, x, z, r, m, depth=26):
        L = Part()
        L.lathe([(depth, 0.1), (depth, r), (0, r * 0.88), (-4, 0.1)], m, axis='Y', seg=24, closed=True)
        ob = finish(L, name, coll=ct)
        ob.location = (x / 1000, (F - 48) / 1000, z / 1000)
        LAMPS.append(dict(name=name, object=ob.name, colour='red' if m == M['red_lens'] else 'white', end='rear',
                          pos_mm=[x, F - 48, z], note='HeadlightProxy renderer on the TENDER; driven by the engine rear '
                          'switch (headlightsRear) over the coupling'))
    for sx, nm in ((1, 'R'), (-1, 'L')):
        lens('lamp_T_head_white_' + nm, sx * 520, 1650, 128, M['lens'], depth=30)
        lens('lamp_T_marker_white_' + nm, sx * 640, 1330, 58, M['lens'])
        lens('lamp_T_marker_red_' + nm, sx * 820, 1330, 58, M['red_lens'])

    # ---------------------------------------------------------- bogies + wheelsets
    BOGIES = []
    for bi, up in enumerate(U_PIV):
        bn = 'tender_bogie_' + 'FR'[bi]
        q = Part()
        for s in (1, -1):
            def X(a, s=s):
                return s * a
            fr = [(-1450, 880), (-1450, 960), (-1350, 1000), (1350, 1000), (1450, 960), (1450, 880), (1150, 860),
                  (700, 860), (450, 650), (-450, 650), (-700, 860), (-1150, 860)]
            q.prism(fr, min(X(925), X(995)), max(X(925), X(995)), DK)
            for au in (WB / 2, -WB / 2):
                q.box(min(X(860), X(1040)), max(X(860), X(1040)), au - 125, au + 125, R_WHEEL - 105, R_WHEEL + 115, K)
                q.cyl(min(X(1040), X(1062)), max(X(1040), X(1062)), 92, DK, seg=16, M=Matrix.Translation((0, au, R_WHEEL)))
                for du in (-70, 70):                                                             # primary coil springs
                    coil = [(R_WHEEL + 115 + 220 * i / 8, 58 if i % 2 else 70) for i in range(9)]
                    q.lathe(coil, M['spring'], axis='Z', seg=8, closed=False, M=Matrix.Translation((X(950), au + du, 0)))
                ang0 = pi if au > 0 else 0.0
                blk = arc_pts(au, R_WHEEL, R_WHEEL + 10, ang0 - radians(13), ang0 + radians(13), 5) + \
                    list(reversed(arc_pts(au, R_WHEEL, R_WHEEL + 75, ang0 - radians(12), ang0 + radians(12), 5)))
                q.prism(blk, min(X(705), X(805)), max(X(705), X(805)), M['cast'])
                bu = au + (-1 if au > 0 else 1) * (R_WHEEL + 75)
                q.box(min(X(735), X(775)), max(X(735), X(775)), bu - 18, bu + 18, R_WHEEL, 860, K)  # hanger
            for du in (-140, 140):                                                               # secondary springs + side bearers
                coil = [(800 + 190 * i / 8, 66 if i % 2 else 80) for i in range(9)]
                q.lathe(coil, M['spring'], axis='Z', seg=8, closed=False, M=Matrix.Translation((X(860), du, 0)))
            q.box(min(X(800), X(920)), max(X(800), X(920)), -230, 230, 990, 1010, K)
            q.box(min(X(820), X(900)), max(X(820), X(900)), -60, 60, 1010, Z_SOLE - 1, RUB)
            q.cyl(-470, -240, 85, K, axis='Y', seg=16, M=Matrix.Translation((X(1060), 0, 760)))  # brake cylinder
            q.cyl(-240, -225, 100, K, axis='Y', seg=16, M=Matrix.Translation((X(1060), 0, 760)))
            q.box(min(X(995), X(1010)), max(X(995), X(1010)), -480, -220, 700, 820, K)
            yd0 = Vector((X(1010), 1300, 940))                                                    # yaw damper, frame end -> body
            q.cyl(-520, 0, 32, K, axis='Y', seg=10,
                  M=Matrix.Translation(yd0) @ Matrix.Rotation(radians(-12), 4, 'X'))
        q.box(-925, 925, -230, 230, 660, 820, DK)                                                # bolster
        q.cyl(820, 1000, 210, K, axis='Z', seg=16)                                               # centre pivot
        for au in (WB / 2, -WB / 2):
            bu = au + (-1 if au > 0 else 1) * (R_WHEEL + 60)
            q.cyl(-800, 800, 30, K, seg=10, M=Matrix.Translation((0, bu, R_WHEEL - 40)))        # brake beam
        bob = finish(q, bn, coll=ct)
        bob.location = (0, up / 1000, 0)
        wsl = []
        for k, au in enumerate((WB / 2, -WB / 2)):
            wn = 'tender_wheelset_%d' % (2 * bi + k + 1)
            q = Part()
            for s in (1, -1):
                def X(a, s=s):
                    return s * a
                prof = [(680, 468), (680, 543), (690, 555), (708, 547), (724, 526), (815, 522), (815, 468)]
                q.lathe([(X(a), r) for a, r in prof], TYRE, seg=36)
                q.lathe([(X(705), 160), (X(775), 160), (X(775), 470), (X(705), 470)], B, seg=24)    # monobloc web
                q.lathe([(X(690), 95), (X(830), 95), (X(830), 185), (X(690), 185)], B, seg=20)
                q.cyl(X(830), X(860), 110, DK, seg=16)
            q.cyl(-690, 690, 95, DK, seg=12)
            q.bm.normal_update()
            for f in q.bm.faces:                                                                 # white rims like the engine
                if f.material_index == TYRE and abs(f.normal.x) > 0.95 and abs(f.calc_center_median().x) > 810:
                    f.material_index = WHT
            wob = finish(q, wn, coll=ct)
            wob.parent = bob
            wob.location = (0, au / 1000, R_WHEEL / 1000)
            wsl.append(dict(object=wn, u_mm=up + au, radius_mm=R_WHEEL))
        BOGIES.append(dict(object=bn, pivot_u_mm=up, wheelbase_mm=WB, wheelsets=wsl))

    # ---------------------------------------------------------- info for the CCL build
    INFO.update(dict(
        car='5AT tender (separate DV car, close-coupled behind the engine)',
        car_origin_mm=[0, (U_PIV[0] + U_PIV[1]) / 2, 0],
        note_coords='all positions are in the ENGINE frame (u forward from the driving axle); subtract car_origin for tender-local',
        body_u_mm=[U_TR, U_TF], length_over_buffers_mm=round(U_TF - (U_TR - 110 - 550)),
        front_coupling=dict(u_mm=(U_TF - 5060) / 2 + 0, z_mm=Z_BUF, note='drawbar to the engine drag beam (no buffers)'),
        rear_coupling=dict(u_mm=U_TR - 110 - 550, z_mm=Z_BUF, buffers_x_mm=[-863, 863]),
        bogies=BOGIES,
        capacities=dict(water_L=45000, oil_t=7.0, oil_m3_light_oil=round(7.0 / 0.85, 2), loaded_mass_t=80,
                        tare_estimate_t=28, source='wiki infobox (10,000 imp gal, 7 long tons light oil); paper (80 t, 20 t axle load)'),
        oil_sockets=['tender_oil_socket_R', 'tender_oil_socket_L'],
        water_target='tender_water_lid_F/R (coaming on the rear deck)',
        battery=dict(where='well-tank compartment between the bogies, louvred doors both sides',
                     sharing='ResourceSharerController (ElectricCharge), see HYBRID_ELECTRICS.md',
                     charging='native BE2 socket behind each front battery-compartment door'),
        handbrake='tender_handbrake (DV wheel, interactive)',
        static=['tender_body', 'tender_vestibule_fittings', 'tender_oil_filler_necks', 'tender_battery_bays',
                'tender_rear_lamps', 'tender_bogie_F', 'tender_bogie_R']))
    return out
