"""5AT running gear, checkpoint 2.
Run:  blender -b --factory-startup -P build_running_gear.py -- <outdir> [frames]
Builds chassis + running gear, bakes one wheel revolution, saves .blend,
renders stills + animation frames to <outdir>."""
import bpy
import sys
import os
from math import sin, cos, pi, radians, degrees, atan2, hypot, sqrt
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kin  # noqa: E402
import geo  # noqa: E402
from geo import Part, mat, finish, axis_matrix, i_section, rect_section, arc_pts, boolean_diff  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else os.path.join(HERE, '..', 'renders', 'rg_v1'))
NFR = int(argv[1]) if len(argv) > 1 else 72
RENDER = (argv[2] if len(argv) > 2 else 'all')
os.makedirs(OUT, exist_ok=True)

G = kin.G
G['a_cl'] = 175.6                     # fitted for 7 mm lead (design.py)
BETA = pi / 2 - G['alpha']            # return crank phase, forward gear
D_FWD = 350.0                         # die position for ~75 % cut-off
D_REV = 260.0                         # full reverse die position (~80 % cut-off running backwards)
ALPHA = G['alpha']
A = kin.A

# ------------------------------------------------------------------ scene
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'

COLL = {}
for cname in ('chassis', 'wheels', 'motion', 'valvegear', 'body', 'cab', 'ground'):
    c = bpy.data.collections.new(cname)
    scene.collection.children.link(c)
    COLL[cname] = c


def hexcol(h):
    h = h.lstrip('#')
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (*lin, 1.0)


def make_mat(name, col, metal=0.0, rough=0.5, coat=0.0):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = hexcol(col)
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = rough
    if coat and 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = coat
    m.diffuse_color = hexcol(col)
    geo.MATS[name] = m
    mat(name)


make_mat('paint_blue', '#1F2F6B', 0.0, 0.38, 0.15)
make_mat('paint_yellow', '#E6B800', 0.0, 0.35, 0.4)
make_mat('paint_black', '#0E0E0E', 0.0, 0.78, 0.0)
make_mat('steel_bright', '#C8CCD2', 0.7, 0.3)
make_mat('steel_dark', '#5E6268', 1.0, 0.4)
make_mat('tyre_steel', '#A0A4AA', 1.0, 0.3)
make_mat('paint_white', '#E6E6E2', 0.0, 0.4)
make_mat('cast_iron', '#2B2B2B', 0.6, 0.75)
make_mat('rail_steel', '#8A8C90', 1.0, 0.35)
make_mat('sleeper', '#8C8880', 0.0, 0.9)
make_mat('ballast', '#5E5850', 0.0, 1.0)
make_mat('paint_orange', '#E8901C', 0.0, 0.38, 0.15)
make_mat('brass', '#C9A24A', 1.0, 0.28)
make_mat('dial_face', '#F2EEE2', 0.0, 0.45)
make_mat('paint_red', '#B01818', 0.0, 0.4)
make_mat('wood', '#5A3A22', 0.0, 0.55)
make_mat('leather', '#2E2A26', 0.0, 0.7)
make_mat('water', '#7FA6B8', 0.0, 0.05)
make_mat('glow', '#FF7A1A', 0.0, 0.5)
make_mat('cab_interior', '#CFC8B0', 0.0, 0.6)
make_mat('rubber', '#111111', 0.0, 0.8)
make_mat('cabinet_grey', '#7C8288', 0.2, 0.5)
make_mat('cloth', '#2E3A4F', 0.0, 0.95)
make_mat('lamp_red', '#B01010', 0.0, 0.15)
make_mat('soot', '#050505', 0.0, 1.0)
make_mat('glass', '#26303A', 0.0, 0.05)
make_mat('lamp_lens', '#FFF4D6', 0.0, 0.1)
_g = geo.MATS['glass'].node_tree.nodes.get('Principled BSDF')
_g.inputs['Alpha'].default_value = 0.35
try:
    geo.MATS['glass'].surface_render_method = 'BLENDED'
except Exception:
    pass
_l = geo.MATS['lamp_lens'].node_tree.nodes.get('Principled BSDF')
_l.inputs['Emission Color'].default_value = (1.0, 0.92, 0.75, 1)
_l.inputs['Emission Strength'].default_value = 3.0
_w = geo.MATS['glow'].node_tree.nodes.get('Principled BSDF')
_w.inputs['Emission Color'].default_value = (1.0, 0.45, 0.1, 1)
_w.inputs['Emission Strength'].default_value = 6.0

M_BLUE, M_YEL, M_BLK = mat('paint_blue'), mat('paint_yellow'), mat('paint_black')
M_BRT, M_DRK, M_TYRE, M_WHT, M_CI = mat('steel_bright'), mat('steel_dark'), mat('tyre_steel'), mat('paint_white'), mat('cast_iron')

R_DRV, R_BOG = G['R_drv'], G['R_bogie']
AXLES = G['axles']


# ------------------------------------------------------------------ wheels
def coupled_wheel(p, s, crank_ang, driver):
    """one coupled wheel on side s (+1 right, -1 left), in wheelset-local mm
    (axle centre at origin). crank_ang = local angle of the crankpin."""
    def X(a):
        return s * a
    # tyre
    prof = [(680, 868), (680, 958), (690, 970), (708, 962), (724, 941), (820, 936), (820, 868)]
    p.lathe([(X(a), r) for a, r in prof], M_TYRE, seg=72)
    # wheel centre with lightening holes (Bulleid-Firth-Brown style disc)
    disc = Part()
    disc.lathe([(X(700), 230), (X(790), 230), (X(790), 880), (X(700), 880)], M_BLUE, seg=72)
    cut = Part()
    for k in range(12):
        a = radians(15 + 30 * k)
        da = (degrees(a - crank_ang) + 180) % 360 - 180
        if abs(da) < 32 or abs(da) > 118:
            continue
        cy, cz = 650 * cos(a), 650 * sin(a)
        cut.cyl(X(650), X(840), 88, M_BLUE, seg=24,
                M=Matrix.Translation((0, cy, cz)))
    p.merge_mesh(boolean_diff(disc, cut), m=M_BLUE)
    # balance weight opposite the crank
    bw = arc_pts(0, 0, 862, crank_ang + pi - radians(58), crank_ang + pi + radians(58), 16) + \
        list(reversed(arc_pts(0, 0, 520, crank_ang + pi - radians(50), crank_ang + pi + radians(50), 12)))
    p.prism(bw, X(688), X(802), M_BLUE)
    # hub
    p.lathe([(X(690), 125), (X(835), 125), (X(835), 230), (X(800), 270), (X(700), 270), (X(688), 240)], M_BLUE, seg=48)
    p.cyl(X(835), X(860), 150, M_DRK, seg=40)
    # crank boss + pin
    cy, cz = G['r'] * cos(crank_ang), G['r'] * sin(crank_ang)
    T = Matrix.Translation((0, cy, cz))
    p.cyl(X(690), X(835), 200 if driver else 175, M_BLUE, seg=40, M=T)
    if driver:
        p.cyl(X(835), X(1040), 95, M_DRK, seg=32, M=T)
        p.cyl(X(1036), X(1060), 112, M_BRT, seg=32, M=T)
        # return crank: arm from main pin to E
        e = G['e_ret']
        ey, ez = e * cos(crank_ang + BETA), e * sin(crank_ang + BETA)
        L = hypot(ey - cy, ez - cz)
        ang = atan2(ez - cz, ey - cy)
        Mrc = Matrix.Translation((0, cy, cz)) @ Matrix.Rotation(ang, 4, 'X')
        arm = [(0, -95), (L, -55), (L, 55), (0, 95)]
        p.prism([(y, z) for y, z in arm], X(1062), X(1092), M_BRT, M=Mrc)
        # Raised bearing cheeks avoid coincident caps with the flat crank arm.
        p.cyl(X(1060), X(1094), 112, M_BRT, seg=32, M=T)
        p.cyl(X(1060), X(1094), 70, M_BRT, seg=32, M=Matrix.Translation((0, ey, ez)))
        p.cyl(X(1092), X(1245), 42, M_DRK, seg=24, M=Matrix.Translation((0, ey, ez)))
        p.cyl(X(1242), X(1258), 58, M_BRT, seg=24, M=Matrix.Translation((0, ey, ez)))
    else:
        p.cyl(X(835), X(945), 57.5, M_DRK, seg=28, M=T)
        p.cyl(X(940), X(955), 75, M_BRT, seg=28, M=T)


def whitewall(p, xmin):
    p.bm.normal_update()
    for f in p.bm.faces:
        if f.material_index == M_TYRE and abs(f.normal.x) > 0.95 and abs(f.calc_center_median().x) > xmin:
            f.material_index = M_WHT


def coupled_wheelset(name, u):
    p = Part()
    for s, ca in ((+1, 0.0), (-1, pi / 2)):
        coupled_wheel(p, s, ca, name == 'wheelset_driving')
    p.cyl(-690, 690, 118, M_DRK, seg=40)
    whitewall(p, 815)
    ob = finish(p, name, loc=(0, u / 1000, R_DRV / 1000), bevel=0, coll=COLL['wheels'])
    return ob


def bogie_wheelset(name, u):
    p = Part()
    for s in (+1, -1):
        def X(a, s=s):
            return s * a
        prof = [(680, 400), (680, 475), (690, 487), (708, 479), (724, 458), (815, 454), (815, 400)]
        p.lathe([(X(a), r) for a, r in prof], M_TYRE, seg=60)
        disc = Part()
        disc.lathe([(X(700), 150), (X(780), 150), (X(780), 410), (X(700), 410)], M_BLUE, seg=60)
        cut = Part()
        for k in range(6):
            a = radians(30 + 60 * k)
            cut.cyl(X(650), X(830), 62, M_BLUE, seg=20, M=Matrix.Translation((0, 285 * cos(a), 285 * sin(a))))
        p.merge_mesh(boolean_diff(disc, cut), m=M_BLUE)
        p.lathe([(X(690), 95), (X(820), 95), (X(820), 160), (X(790), 185), (X(700), 185), (X(688), 165)], M_BLUE, seg=40)
        p.cyl(X(820), X(840), 115, M_DRK, seg=32)
    p.cyl(-690, 690, 95, M_DRK, seg=32)
    whitewall(p, 810)
    return finish(p, name, loc=(0, u / 1000, R_BOG / 1000), coll=COLL['wheels'])


# ------------------------------------------------------------------ rods
def rod_I(p, L, h0, h1, hmid, wf, tw, tf, eye0, eye1, xc, x_th, m=M_BRT, profile=None):
    """I-section rod along +Y from 0 to L in plane xc (local mm).
    eye = (outer radius, lateral thickness)."""
    secs = []
    n = 14
    y0, y1 = eye0[0] * 0.6, L - eye1[0] * 0.6
    for i in range(n + 1):
        t = i / n
        y = y0 + (y1 - y0) * t
        if profile:
            h = profile(t)
        else:
            # taper: h0 -> hmid at 0.5 -> h1
            h = h0 + (hmid - h0) * min(1, t / 0.5) if t <= 0.5 else hmid + (h1 - hmid) * (t - 0.5) / 0.5
        secs.append((y, i_section(h, wf, tw, tf, xc)))
    p.loft(secs, m)
    for y, (r, th) in ((0.0, eye0), (L, eye1)):
        p.cyl(xc - th / 2, xc + th / 2, r, m, seg=36, M=Matrix.Translation((0, y, 0)))


def bar(p, L, h0, h1, w, eye0, eye1, xc, m=M_BRT, n=6):
    """rectangular-section bar along +Y, depth tapering h0 -> h1."""
    y0, y1 = eye0[0] * 0.5, L - eye1[0] * 0.5
    secs = [(y0 + (y1 - y0) * i / n, rect_section(h0 + (h1 - h0) * i / n, w, xc, r=6, n=2)) for i in range(n + 1)]
    p.loft(secs, m)
    for y, (r, th) in ((0.0, eye0), (L, eye1)):
        p.cyl(xc - th / 2 - 1, xc + th / 2 + 1, r, m, seg=28, M=Matrix.Translation((0, y, 0)))


OBJ = {}


def side_parts(s, sname):
    """build all moving motion parts for one side; returns dict of objects.
    All are built in local mm with the pivot at the local origin, for the
    RIGHT side, and mirrored for the left."""
    mir = s < 0
    o = {}
    # coupling rods (translate only). origin at driving crankpin.
    lead, trail = AXLES['lead'], AXLES['trail']
    p = Part()
    rod_I(p, lead, 125, 125, 190, 62, 26, 18, (118, 60), (128, 34), 900,
          None, profile=lambda t: 125 + 65 * sin(pi * t))
    o['coupling_front'] = finish(p, 'coupling_rod_front_' + sname, bevel=3, coll=COLL['motion'], mirror=mir)
    p = Part()
    rod_I(p, -trail, 125, 125, 190, 62, 26, 18, (128, 34), (118, 60), 900,
          None, profile=lambda t: 125 + 65 * sin(pi * t))
    # rear rod is built forward from the trailing pin; flip so origin = driving pin
    import bmesh
    bmesh.ops.transform(p.bm, matrix=Matrix.Scale(-1, 4, (0, 1, 0)), verts=p.bm.verts)
    o['coupling_rear'] = finish(p, 'coupling_rod_rear_' + sname, bevel=3, coll=COLL['motion'], mirror=mir)
    # connecting rod: origin at crosshead (small end), +Y towards big end
    p = Part()
    rod_I(p, G['L'], 110, 180, 180, 72, 28, 20, (95, 70), (178, 72), 1000, None,
          profile=lambda t: 110 + 70 * min(1.0, t / 0.5))
    p.cyl(1035, 1048, 120, M_DRK, seg=36, M=Matrix.Translation((0, G['L'], 0)))   # bearing cover
    o['conrod'] = finish(p, 'connecting_rod_' + sname, bevel=3, coll=COLL['motion'], mirror=mir)
    # crosshead + piston rod + tail rod (moves along cylinder axis). origin at gudgeon pin.
    p = Part()
    p.box(940, 1035, -185, 185, -160, 160, M_BRT)
    p.box(932, 1043, -200, 200, 133, 163, M_DRK)        # top slipper
    p.box(932, 1043, -200, 200, -163, -133, M_DRK)      # bottom slipper
    p.cyl(930, 1045, 62, M_DRK, seg=28)                 # gudgeon pin
    arm = [(-60, -150), (60, -150), (42, -G['xh_arm'] - 10), (-42, -G['xh_arm'] - 10)]
    p.prism(arm, 1035, 1048, M_BRT)                     # crosshead arm (outboard of conrod, inboard of comb. lever)
    p.cyl(1035, 1125, 30, M_DRK, seg=20, M=Matrix.Translation((0, 0, -G['xh_arm'])))
    p.cyl(1035, 1048, 50, M_BRT, seg=24, M=Matrix.Translation((0, 0, -G['xh_arm'])))
    # piston rod: forward along local +Y (cylinder axis), into the cylinder
    p.lathe([(185, 45), (G['K'] - 60, 45)], M_BRT, axis='Y', seg=24, closed=False,
            M=Matrix.Translation((1000, 0, 0)))
    p.lathe([(G['K'] - 60, 222), (G['K'] + 60, 222)], M_DRK, axis='Y', seg=40, closed=False,
            M=Matrix.Translation((1000, 0, 0)))     # piston head (hidden in cylinder)
    p.lathe([(G['K'] + 60, 45), (G['K'] + 650, 45)], M_BRT, axis='Y', seg=24, closed=False,
            M=Matrix.Translation((1000, 0, 0)))     # tail rod
    o['crosshead'] = finish(p, 'crosshead_piston_' + sname, bevel=3, coll=COLL['motion'], mirror=mir)
    # --- valve gear ---
    # eccentric rod: origin at return-crank pin E, +Y to link foot
    p = Part()
    bar(p, kin_l_ecc, 80, 95, 30, (68, 34), (62, 34), 1222)
    o['ecc_rod'] = finish(p, 'eccentric_rod_' + sname, bevel=2, coll=COLL['valvegear'], mirror=mir)
    # expansion link: origin at trunnion, local frame = link_point() frame
    p = Part()
    Rr = G['Rr']

    def lp(d, off=0.0):
        """local (y,z) of arc point at arc length d, offset radially by off"""
        rr = Rr + off
        return (Rr - rr * cos(d / Rr), -rr * sin(d / Rr))
    band_out = [lp(-430 + 1030 * i / 24, 62) for i in range(25)]
    band_in = [lp(-430 + 1030 * i / 24, -62) for i in range(25)]
    outline = band_out + list(reversed(band_in))
    for x0, x1 in ((1074, 1094), (1146, 1166)):
        p.prism(outline, x0, x1, M_BRT)
    for d in (-430, 600):                      # end blocks
        y, z = lp(d)
        p.box(1074, 1166, y - 50, y + 50, z - 25, z + 25, M_BRT,
              M=Matrix.Translation((0, 0, 0)))
    p.cyl(1044, 1196, 45, M_DRK, seg=24)        # trunnion pins
    fy, fz = lp(G['f_foot'])
    p.cyl(1166, 1240, 40, M_DRK, seg=24, M=Matrix.Translation((0, fy, fz)))
    p.cyl(1166, 1186, 70, M_BRT, seg=24, M=Matrix.Translation((0, fy, fz)))
    o['link'] = finish(p, 'expansion_link_' + sname, bevel=2, coll=COLL['valvegear'], mirror=mir)
    # radius rod: origin at die block, +Y towards combination-lever top
    p = Part()
    bar(p, Rr, 110, 78, 30, (62, 30), (58, 30), 1120)
    p.box(1098, 1142, -55, 55, -45, 45, M_DRK)     # die block
    p.cyl(1050, 1135, 30, M_DRK, seg=20, M=Matrix.Translation((0, Rr, 0)))
    p.cyl(1115, 1195, 26, M_DRK, seg=20, M=Matrix.Translation((0, G['q_lift'], 0)))
    o['radius_rod'] = finish(p, 'radius_rod_' + sname, bevel=2, coll=COLL['valvegear'], mirror=mir)
    # combination lever: origin at top pin, built down -Z
    p = Part()
    b, a = G['b_cl'], G['a_cl']
    secs = []
    for i in range(9):
        t = i / 8
        z = -45 - (b - 90) * t
        w = 105 - 35 * t
        secs.append((z, [(x, y) for x, y in rect_section(w, 40, 1070, r=6, n=2)]))
    # loft along -Z: reuse loft (which runs along Y) then rotate -90 about X
    import bmesh
    q = Part()
    q.loft(secs, M_BRT)
    bmesh.ops.transform(q.bm, matrix=Matrix.Rotation(-pi / 2, 4, 'X'), verts=q.bm.verts)
    # loft built along +Y with y=z-values (negative) -> rotating -90 maps +Y to -Z... fix sign below
    bmesh.ops.transform(q.bm, matrix=Matrix.Scale(-1, 4, (0, 0, 1)), verts=q.bm.verts)
    q.bm.to_mesh(_tmp_me := bpy.data.meshes.new('t'))
    q.bm.free()
    p.merge_mesh(_tmp_me)
    bpy.data.meshes.remove(_tmp_me)
    for z, r in ((0, 58), (-a, 50), (-b, 52)):
        p.cyl(1050, 1090, r, M_BRT, seg=28, M=Matrix.Translation((0, 0, z)))
    p.cyl(1045, 1100, 26, M_DRK, seg=20, M=Matrix.Translation((0, 0, -a)))
    p.cyl(1045, 1125, 28, M_DRK, seg=20, M=Matrix.Translation((0, 0, -b)))
    o['comb_lever'] = finish(p, 'combination_lever_' + sname, bevel=2, coll=COLL['valvegear'], mirror=mir)
    # union link: origin at crosshead-arm pin, +Y to lever bottom
    p = Part()
    bar(p, G['l_union'], 70, 70, 26, (46, 26), (46, 26), 1108)
    o['union'] = finish(p, 'union_link_' + sname, bevel=2, coll=COLL['valvegear'], mirror=mir)
    # lifting link: origin at reverse-arm end W, +Y to radius rod pin Q
    p = Part()
    bar(p, G['l_lift'], 60, 60, 20, (40, 20), (40, 20), 1182)
    o['lift_link'] = finish(p, 'lifting_link_' + sname, bevel=2, coll=COLL['valvegear'], mirror=mir)
    # valve spindle: origin at V, along valve axis (local +Y = forward along axis)
    p = Part()
    p.lathe([(0, 32), (640+G['cylinder_offset'], 32)], M_BRT, axis='Y', seg=20, closed=False, M=Matrix.Translation((1070, 0, 0)))
    p.box(1050, 1090, -60, 90, -40, 40, M_BRT)     # spindle crosshead / eye
    o['valve_spindle'] = finish(p, 'valve_spindle_' + sname, bevel=2, coll=COLL['valvegear'], mirror=mir)
    # reverse arm (weighshaft arm): origin at weighshaft, +Y to W
    p = Part()
    bar(p, G['l_arm'], 100, 60, 26, (90, 40), (44, 26), 1182)
    p.cyl(1160, 1215, 26, M_DRK, seg=20, M=Matrix.Translation((0, G['l_arm'], 0)))
    if mir:   # driver's side: reach-rod arm, pointing up from the weighshaft (+90 deg from the lifting arm)
        q = Part()
        bar(q, 430, 80, 50, 24, (62, 30), (34, 30), 1050)
        q.cyl(1030, 1075, 18, M_DRK, seg=12, M=Matrix.Translation((0, 430, 0)))
        _me = bpy.data.meshes.new('t')
        q.bm.to_mesh(_me)
        q.bm.free()
        p.merge_mesh(_me, M=Matrix.Rotation(pi / 2, 4, 'X'))
        bpy.data.meshes.remove(_me)
    o['reverse_arm'] = finish(p, 'reverse_arm_' + sname, bevel=2, coll=COLL['valvegear'], mirror=mir)
    return o


# ------------------------------------------------------------------ static chassis
def chassis():
    cc = COLL['chassis']
    for s, sname in ((1, 'R'), (-1, 'L')):
        mir = s < 0
        p = Part()
        # main frame plate (side elevation outline, u forward)
        fr = [(-5000, 950), (-2790, 950), (-2790, 700), (-2738, 700), (-2738, 1110), (-2418, 1110),
              (-2418, 700), (-160, 700), (-160, 1110), (160, 1110), (160, 700), (1974, 700), (1974, 1110),
              (2294, 1110), (2294, 700), (2560, 700), (2780, 1010), (6650, 1010), (6650, 1250), (6000, 1450),
              (5000, 1600), (-2650, 1600), (-2700, 1340), (-5000, 1340)]   # frames drop below the cab floor
        p.prism(fr, 560, 595, M_BLK)
        # axleboxes & horn guides
        for u in AXLES.values():
            p.box(470, 672, u - 150, u + 150, 790, 1090, M_DRK)
            p.box(595, 640, u - 185, u - 150, 700, 1180, M_BLK)
            p.box(595, 640, u + 150, u + 185, 700, 1180, M_BLK)
        # brake blocks (clasp, both sides of each coupled wheel) + hangers
        for u in AXLES.values():
            for sd in (+1, -1):
                ang0 = radians(-8) if sd > 0 else pi - radians(-8)
                blk = arc_pts(u, R_DRV, 948, ang0 - radians(11), ang0 + radians(11), 6) + \
                    list(reversed(arc_pts(u, R_DRV, 1010, ang0 - radians(10), ang0 + radians(10), 6)))
                p.prism(blk, 692, 818, M_CI)
                by, bz = u + 1040 * cos(ang0), R_DRV + 1040 * sin(ang0)
                p.box(612, 818, by - 30, by + 30, bz - 40, bz + 40, M_BLK)
                hy = u + sd * 1065
                p.prism([(by - 22, bz), (by + 22, bz), (hy + 22, 1450), (hy - 22, 1450)], 612, 640, M_BLK)
        # cylinder (along the inclined axis) ---------------------------------
        Mc = axis_matrix(A[0], A[1], ALPHA)
        offset=G['cylinder_offset']
        Mcx = Mc @ Matrix.Translation((1000, offset, 0))
        # Two visible drain pipes lead clear of the bogie, matching CCL particle seats.
        for drain_u, drain_z in ((5169.7,873.5),(4269.7,838.5)):
            p.cyl(1000,1290,16,M_DRK,axis='X',seg=12,M=Matrix.Translation((0,drain_u,drain_z)))
            p.cyl(1270,1290,23,M_BRT,axis='X',seg=12,M=Matrix.Translation((0,drain_u,drain_z)))
        p.lathe([(3770, 118), (3830, 118), (3830, 245), (3850, 245), (3850, 260), (4870, 260),
                 (4870, 245), (4905, 245), (4905, 90), (5480, 80), (5490, 92), (5520, 92), (5520, 0.1), (3770, 0.1)],
                M_BLUE, axis='Y', seg=48, closed=True, M=Mcx)
        for sb in (3990, 4360, 4730):                         # lagging bands
            p.lathe([(sb, 264), (sb + 30, 264), (sb + 30, 256), (sb, 256)], M_BRT, axis='Y', seg=48, closed=True, M=Mcx)
        # twin valve chests (side by side) at n = +433
        for xv in (900, 1062):
            Mv = Mc @ Matrix.Translation((xv, offset, 433))
            p.lathe([(3840, 70), (3870, 150), (4880, 150), (4900, 120), (4900, 0.1), (3840, 0.1)],
                    M_BLUE, axis='Y', seg=36, closed=True, M=Mv)
        # saddle web from frame to cylinder
        p.box(595, 700, 3900+offset, 4800+offset, -95, 520, M_BLUE, M=Mc)
        # slidebars (alligator) + motion bracket
        for n0, n1 in ((165, 205), (-205, -165)):
            # Lower guide stops before the bogie's swept wheel envelope. Even
            # at the forward stroke end, >300 mm of its 400 mm slipper remains
            # supported; the full-length upper guide reaches the cylinder.
            end=3700 if n0<0 else 3790+offset
            p.box(948, 1028, 2600, end, n0, n1, M_BRT, M=Mc)
        p.box(948, 1028, 3770+offset, 3840+offset, -200, 200, M_BLK, M=Mc)
        p.box(700, 1030, 2470, 2560, 1895, 2200, M_BLK)          # hangs from running board, over the leading wheel
        p.box(940, 1030, 2470, 2560, 1245, 1985, M_BLK)          # drop to slidebars
        # expansion link brackets + girder
        tu, tv = G['trunnion']
        for x0, x1 in ((1028, 1043), (1198, 1214)):
            p.prism([(tu - 110, tv - 95), (tu + 110, tv - 95), (tu + 110, tv + 95), (tu - 260, tv + 95), (tu - 260, tv + 25)],
                    x0, x1, M_BLK)
            p.cyl(x0-1, x1+1, 70, M_DRK, seg=24, M=Matrix.Translation((0, tu, tv)))
        p.box(595, 1214, tu - 340, tu - 250, tv + 10, tv + 95, M_BLK)
        # weighshaft bearing bracket
        wu, wv = G['weighshaft']
        p.box(700, 760, wu - 80, wu + 80, wv - 70, 2200, M_BLK)  # weighshaft bearing, hung from running board
        # buffer beam / buffers / drag beam (only once, built on right side pass)
        if s > 0:
            # Follow the narrowing nose: the old full-width rectangular beam
            # protruded through both swept fairing corners as yellow tabs.
            p.loft([(u, [(x, z + 1005) for x, z in rect_section(490, width, r=55, n=8)])
                    for u, width in ((6600, 2380), (6700, 2090))], M_YEL)
            p.box(-1300, 1300, -5060, -4960, 820, 1260, M_BLK)
            for bx in (-863, 863):
                Mb = Matrix.Translation((bx, 0, 1004))
                p.lathe([(6700, 125), (7090, 110), (7090, 72), (7220, 72), (7220, 0.1), (6700, 0.1)],
                        M_BLK, axis='Y', seg=36, closed=True, M=Mb)
                # Broad rounded rectangular buffer heads, as in the watercolor.
                p.loft([(u, [(x+bx,z+1004) for x,z in rect_section(h,w,r=85,n=8)])
                        for u,w,h in ((7205,445,340),(7235,465,355),(7250,430,320))],M_DRK)
            # stretchers between frames
            for u in (-1300, 1150, 3300):
                p.box(-560, 560, u - 40, u + 40, 900, 1500, M_BLK)
        finish(p, 'chassis_' + sname, bevel=0, coll=cc, mirror=mir)
        # Separate frame/brakes so the complete leading bogie can swivel in DV.
        p = Part()
        p.prism([(3480, 560), (5950, 560), (5950, 840), (3480, 840)], 405, 432, M_BLK)
        for u in G['bogie_axles']:
            p.box(432, 640, u - 130, u + 130, 340, 600, M_DRK)
            ang0 = 0.0
            blk = arc_pts(u, R_BOG, 462, -radians(14), radians(14), 6) + list(reversed(arc_pts(u, R_BOG, 520, -radians(13), radians(13), 6)))
            p.prism(blk, 692, 812, M_CI)
        finish(p, 'leading_bogie_frame_' + sname, bevel=0, coll=cc, mirror=mir)
    # bogie centre + weighshaft (symmetric)
    p = Part()
    p.box(-405, 405, G['bogie_pivot'] - 220, G['bogie_pivot'] + 220, 600, 820, M_BLK)
    p.lathe([(820, 260), (900, 240), (900, 0.1), (820, 0.1)], M_DRK, axis='X', seg=36, closed=True,
            M=Matrix.Translation((0, G['bogie_pivot'], 0)) @ Matrix.Rotation(-pi / 2, 4, 'Y'))
    finish(p, 'leading_bogie_centre', bevel=0, coll=cc)
    p = Part()
    wu, wv = G['weighshaft']
    for sx in (1, -1):   # weighshaft stubs (cross-shaft runs low between the frames)
        p.cyl(sx * 700, sx * 1200, 58, M_DRK, seg=24, M=Matrix.Translation((0, wu, wv)))
    finish(p, 'chassis_centre', bevel=0, coll=cc)


def ground():
    cc = COLL['ground']
    p = Part()
    rail = [(-36, -172), (36, -172), (36, -150), (8, -135), (8, -40), (36, -30), (36, 0), (-36, 0), (-36, -30), (-8, -40), (-8, -135), (-36, -150)]
    for xr in (-753.5, 753.5):
        secs = [(y, [(x + xr, z) for x, z in rail]) for y in (-17000, 14000)]
        p.loft(secs, mat('rail_steel'))
    for k in range(-26, 22):
        y = k * 650
        p.box(-1300, 1300, y - 125, y + 125, -322, -172, mat('sleeper'))
    p.box(-2600, 2600, -17000, 14000, -420, -300, mat('ballast'))
    finish(p, 'track', coll=cc, smooth_angle=20)


# ------------------------------------------------------------------ build
gears = {}
for s, sname in ((1, 'R'), (-1, 'L')):
    gears[sname] = kin.centred_gear(BETA, D_FWD)
kin_l_ecc = gears['R'].l_ecc

chassis()
ground()
import body  # noqa: E402
BODY = body.build(COLL, dict(blue=M_BLUE, yellow=M_YEL, black=M_BLK, bright=M_BRT, dark=M_DRK, orange=mat('paint_orange'),
                              glass=mat('glass'), lens=mat('lamp_lens'), soot=mat('soot'), interior_mat=geo.MATS['cab_interior'], rubber=mat('rubber'),
                              grey=mat('cabinet_grey'), white=mat('paint_white'), red=mat('paint_red'), face=mat('dial_face'),
                              wood=mat('wood'), cloth=mat('cloth'), red_lens=mat('lamp_red')))
import cab  # noqa: E402
CAB = cab.build(COLL, dict(blue=M_BLUE, black=M_BLK, bright=M_BRT, dark=M_DRK, glass=mat('glass'), brass=mat('brass'),
                           face=mat('dial_face'), red=mat('paint_red'), wood=mat('wood'), leather=mat('leather'),
                           water=mat('water'), glow=mat('glow'), lens=mat('lamp_lens'), grey=mat('cabinet_grey'),
                           white=mat('paint_white'), yellow=M_YEL), outdir=OUT)
import tender  # noqa: E402
TENDER = tender.build(COLL, dict(blue=M_BLUE, yellow=M_YEL, black=M_BLK, bright=M_BRT, dark=M_DRK, orange=mat('paint_orange'),
                                 glass=mat('glass'), grey=mat('cabinet_grey'), red=mat('paint_red'), rubber=mat('rubber'),
                                 tyre=M_TYRE, white=M_WHT, water=mat('water'), face=mat('dial_face'), lens=mat('lamp_lens'),
                                 red_lens=mat('lamp_red'), interior=mat('cab_interior'), spring=mat('steel_dark'),
                                 cast=mat('cast_iron')))
import json as _json  # noqa: E402
with open(os.path.join(OUT, 'tender.json'), 'w') as fh:
    _json.dump(dict(info=tender.INFO, controls=tender.CONTROLS, animated=tender.ANIM, lamps=tender.LAMPS,
                    static=tender.INFO['static']), fh, indent=1)
WS = {
    'lead': coupled_wheelset('wheelset_leading', AXLES['lead']),
    'drv': coupled_wheelset('wheelset_driving', AXLES['drv']),
    'trail': coupled_wheelset('wheelset_trailing', AXLES['trail']),
}
BOG = [bogie_wheelset('bogie_wheelset_%d' % (i + 1), u) for i, u in enumerate(G['bogie_axles'])]
PARTS = {sname: side_parts(s, sname) for s, sname in ((1, 'R'), (-1, 'L'))}


# ------------------------------------------------------------------ animation bake
def put(ob, u, v, rx, frame, x=0.0):
    ob.location = (x / 1000, u / 1000, v / 1000)
    ob.rotation_euler = (rx, 0, 0)
    ob.keyframe_insert('location', frame=frame)
    ob.keyframe_insert('rotation_euler', frame=frame)


scene.render.fps = 30
TH0 = ALPHA - pi            # right crank angle at frame 0 -> LEFT side at mid-stroke (drawing pose)
VL = gears['R'].valve_line  # valve chest is fixed: one valve line for every reverser setting


def d_of(rv):
    """DV reverser value (-1 full reverse .. +1 full forward) -> die position (mm)"""
    return D_FWD * rv if rv >= 0 else D_REV * rv


def march(gear, th_from, th_to, steps=60):
    gear._guess = None
    for k in range(steps + 1):
        gear.solve(th_from + (th_to - th_from) * k / steps)


def gear_pair(rv):
    gp = {}
    for s, sname in ((1, 'R'), (-1, 'L')):
        g = kin.gear_at(d_of(rv), VL)
        march(g, ALPHA - pi / 2, TH0 if s > 0 else TH0 + pi / 2)
        gp[sname] = g
    return gp


# --- one wheel revolution per reverser setting (Unity: 1D blend tree on 'reverser', wheel drives normalized time)
CLIPS = [('wheel_fwd100', 1.0, 0), ('wheel_fwd75', 0.75, 100), ('wheel_fwd50', 0.5, 200), ('wheel_fwd25', 0.25, 300),
         ('wheel_mid', 0.0, 400), ('wheel_rev25', -0.25, 500), ('wheel_rev50', -0.5, 600), ('wheel_rev75', -0.75, 700),
         ('wheel_rev100', -1.0, 800)]
VG_KEYS = ('ecc_rod', 'link', 'radius_rod', 'comb_lever', 'union', 'lift_link', 'valve_spindle')


def solve_pose(gp, thR):
    out = {}
    for s, sname in ((1, 'R'), (-1, 'L')):
        th = thR if s > 0 else thR + pi / 2
        out[sname] = gp[sname].solve(th)
    return out


def apply_pose(rs, thR, frame=None):
    for key, ob in WS.items():
        (put if frame is not None else pose_only)(ob, AXLES[key], R_DRV, thR, frame)
    for i, ob in enumerate(BOG):
        (put if frame is not None else pose_only)(ob, G['bogie_axles'][i], R_BOG, (thR - TH0) * R_DRV / R_BOG, frame)
    for sname, r in rs.items():
        o = PARTS[sname]
        C = r['C']
        f = put if frame is not None else pose_only
        f(o['coupling_front'], C[0], C[1], 0.0, frame)
        f(o['coupling_rear'], C[0], C[1], 0.0, frame)
        f(o['conrod'], r['P'][0], r['P'][1], r['rod_ang'], frame)
        f(o['crosshead'], r['P'][0], r['P'][1], ALPHA, frame)
        f(o['ecc_rod'], r['E'][0], r['E'][1], r['ecc_ang'], frame)
        f(o['link'], G['trunnion'][0], G['trunnion'][1], r['phi'], frame)
        f(o['radius_rod'], r['D'][0], r['D'][1], r['rr_ang'], frame)
        f(o['comb_lever'], r['Tc'][0], r['Tc'][1], r['psi'], frame)
        f(o['union'], r['H'][0], r['H'][1], r['union_ang'], frame)
        f(o['lift_link'], r['W'][0], r['W'][1], r['lift_ang'], frame)
        f(o['valve_spindle'], r['V'][0], r['V'][1], ALPHA, frame)


def pose_only(ob, u, v, rx, frame=None, x=0.0):
    ob.location = (x / 1000, u / 1000, v / 1000)
    ob.rotation_euler = (rx, 0, 0)


GAMMA = {}
for name, rv, f0 in CLIPS:
    gp = gear_pair(rv)
    GAMMA[rv] = gp['R'].gamma
    for fr in range(NFR + 1):
        thR = TH0 - 2 * pi * fr / NFR
        apply_pose(solve_pose(gp, thR), thR, f0 + fr)
    print('CLIP %-13s frames %4d-%4d  reverser %+.1f  die %+.0f mm  arm %.1f deg' % (name, f0, f0 + NFR, rv, d_of(rv), degrees(GAMMA[rv])))


# --- reverser clip (frames 1000..1100 = reverser -1..+1): weighshaft arms, reach rod, cab wheel + pointer
def gamma_of(rv):
    return kin.gear_at(d_of(rv), VL).gamma


WU, WV = G['weighshaft']
L_REACH_ARM = 430.0
Z_SCREW, U_NUT_MID = 2300.0, -2760.0


def arm_top(gm):
    return (WU + L_REACH_ARM * cos(gm + pi / 2), WV + L_REACH_ARM * sin(gm + pi / 2))


F_mid = arm_top(gamma_of(0.0))
L_REACH = hypot(F_mid[0] - U_NUT_MID, F_mid[1] - Z_SCREW)
p = Part()
bar(p, L_REACH, 44, 44, 22, (30, 26), (34, 26), -1050)
reach = finish(p, 'reach_rod', bevel=2, coll=COLL['valvegear'])
ctl_rev = bpy.data.objects['ctl_reverser']
ctl_ptr = bpy.data.objects['ctl_reverser_pointer']
rev0 = ctl_rev.matrix_basis.copy()
ptr0 = ctl_ptr.matrix_basis.copy()
REV_FRAMES = (1000, 1100)
nut = {}
for k in range(51):
    rv = -1.0 + 2.0 * k / 50
    fr = REV_FRAMES[0] + 2 * k
    gm = gamma_of(rv)
    for sname in ('R', 'L'):
        put(PARTS[sname]['reverse_arm'], WU, WV, gm, fr)
    F = arm_top(gm)
    ur = F[0] - sqrt(L_REACH ** 2 - (F[1] - Z_SCREW) ** 2)
    reach_angle = atan2(Z_SCREW - F[1], ur - F[0])
    if reach_angle < 0:
        reach_angle += 2 * pi  # continuous about 180; no full spin across atan2's branch
    put(reach, F[0], F[1], reach_angle, fr)
    nut[round(rv, 2)] = ur
    ctl_rev.rotation_euler = (0, radians(1080 * rv), 0)        # rest is identity; euler keeps the multi-turn spin
    ctl_rev.keyframe_insert('rotation_euler', frame=fr)
    ctl_ptr.matrix_basis = ptr0 @ Matrix.Translation((0, 0, 0.115 * rv))
    ctl_ptr.keyframe_insert('location', frame=fr)
print('REVERSER clip frames %d-%d; nut travel %.0f..%.0f mm; reach rod %.0f mm' % (REV_FRAMES[0], REV_FRAMES[1], min(nut.values()), max(nut.values()), L_REACH))
cab.REV_RIG.update(dict(
    reverser_clip=dict(frames=list(REV_FRAMES), value_map='normalized time = (reverser.REVERSER + 1) / 2  (G29: x0.4995 + 0.4995)',
                       objects=['reverse_arm_R', 'reverse_arm_L', 'reach_rod', 'ctl_reverser', 'ctl_reverser_pointer']),
    wheel_clips=[dict(name=n, reverser=rv, frames=[f0, f0 + NFR], die_mm=d_of(rv)) for n, rv, f0 in CLIPS],
    wheel_blend='Animator state = 1D blend tree on float param "reverser" (AnimatorPortReaderProxy SET_PARAMETER from '
                'reverser.REVERSER) over the nine wheel clips at thresholds -1,-0.75,...,+1; wheel rotation sets the '
                'state normalized time (WheelRotationViaAnimationProxy). Valve-gear objects: ' + ', '.join(VG_KEYS) +
                '; everything else in the wheel clips is identical across them.',
    bogie_note='bogie wheels are keyed at 2.057 rev per clip for previews only; DV drives them by their own radius proxy'))
# timeline shows the full-forward clip by default
scene.frame_start, scene.frame_end = 0, NFR - 1

# --- blend accuracy: compare linear blend of neighbouring clips with the exact solve at in-between settings
from mathutils import Euler, Vector as _V  # noqa: E402
worst = 0.0
for rv, (ra, rb) in ((0.875, (0.75, 1.0)), (0.375, (0.25, 0.5)), (0.125, (0.0, 0.25)), (-0.125, (-0.25, 0.0)), (-0.625, (-0.75, -0.5)), (-0.875, (-1.0, -0.75))):
    ga, gb, gx = gear_pair(ra), gear_pair(rb), gear_pair(rv)
    w = (rv - ra) / (rb - ra)
    for fr in range(0, NFR, 6):
        thR = TH0 - 2 * pi * fr / NFR
        A_, B_, X_ = solve_pose(ga, thR)['R'], solve_pose(gb, thR)['R'], solve_pose(gx, thR)['R']
        for key in ('Tc', 'D', 'V', 'W', 'U'):
            pa, pb, px = A_[key], B_[key], X_[key]
            bl = (pa[0] + (pb[0] - pa[0]) * w, pa[1] + (pb[1] - pa[1]) * w)
            worst = max(worst, hypot(bl[0] - px[0], bl[1] - px[1]))
print('BLEND max pin error between neighbouring clips: %.1f mm' % worst)

# ------------------------------------------------------------------ stats + save
tris = 0
for ob in scene.objects:
    if ob.type == 'MESH' and ob.users_collection[0].name != 'ground':
        tris += sum(len(p.vertices) - 2 for p in ob.data.polygons)
print('MOVING+CHASSIS triangles: %d  objects: %d' % (tris, len([o for o in scene.objects if o.type == 'MESH'])))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, '5AT_running_gear.blend'))

# ------------------------------------------------------------------ render setup
world = bpy.data.worlds.new('w') if not scene.world else scene.world
scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
nt = world.node_tree
bg = nt.nodes.get('Background')
env = nt.nodes.new('ShaderNodeTexEnvironment')
hdr = os.path.join(os.path.dirname(bpy.app.binary_path), '%d.%d' % bpy.app.version[:2], 'datafiles', 'studiolights', 'world', 'forest.exr')
env.image = bpy.data.images.load(hdr)
mapn = nt.nodes.new('ShaderNodeMapping')
tc = nt.nodes.new('ShaderNodeTexCoord')
nt.links.new(tc.outputs['Generated'], mapn.inputs['Vector'])
mapn.inputs['Rotation'].default_value = (0, 0, radians(140))
nt.links.new(mapn.outputs['Vector'], env.inputs['Vector'])
nt.links.new(env.outputs['Color'], bg.inputs['Color'])
bg.inputs[1].default_value = 1.3
# camera sees a plain backdrop; lighting/reflections still come from the HDRI
bg2 = nt.nodes.new('ShaderNodeBackground')
bg2.inputs[0].default_value = (0.55, 0.58, 0.62, 1)
lp = nt.nodes.new('ShaderNodeLightPath')
mix = nt.nodes.new('ShaderNodeMixShader')
nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0])
nt.links.new(bg.outputs[0], mix.inputs[1])
nt.links.new(bg2.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], nt.nodes.get('World Output').inputs['Surface'])
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try:
        scene.render.engine = eng
        break
    except TypeError:
        continue
print('engine', scene.render.engine)
try:
    scene.eevee.taa_render_samples = 32
except Exception:
    pass
sun = bpy.data.lights.new('sun', 'SUN')
sun.energy = 3.0
sun.angle = radians(3)
so = bpy.data.objects.new('sun', sun)
scene.collection.objects.link(so)
so.rotation_euler = (radians(50), radians(-10), radians(-125))
fill = bpy.data.lights.new('fill', 'AREA')
fill.energy = 800
fill.size = 8
fo = bpy.data.objects.new('fill', fill)
scene.collection.objects.link(fo)
fo.location = (-8, 2, 5)
fo.rotation_euler = (Vector((0, 1, 1)) - fo.location).to_track_quat('-Z', 'Y').to_euler()


def camera(name, loc, target, lens=35, ortho=None):
    cd = bpy.data.cameras.new(name)
    co = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(co)
    co.location = loc
    d = Vector(target) - Vector(loc)
    co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cd.lens = lens
    cd.clip_end = 200
    if ortho:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho
    return co


def render(cam, path, w, h, frame=0, transparent=False):
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = transparent
    if frame is not None:
        scene.frame_set(frame)
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


cam34 = camera('cam_34', (-4.6, 6.3, 1.55), (0.0, 1.4, 1.05), lens=32)
camvg = camera('cam_valvegear', (-3.2, 3.6, 1.6), (0.0, 2.4, 1.3), lens=40)
camside = camera('cam_side', (-6.0, 0.95, 1.98), (0.0, 0.95, 1.98), ortho=1720 * 7.72 / 1000)
camrear = camera('cam_rear34', (-4.2, -6.0, 2.2), (0.0, -0.5, 1.1), lens=32)
camclose = camera('cam_close', (-3.4, 2.9, 1.25), (-0.9, 2.3, 1.25), lens=30)
camlow = camera('cam_low', (-3.9, 7.9, 0.75), (0.0, 1.0, 1.15), lens=30)

campaint = camera('cam_painting', (-6.2, 14.5, 1.3), (0.2, 1.5, 2.1), lens=38)
camfront = camera('cam_front', (-1.2, 22.0, 2.1), (0.0, 6.0, 2.0), lens=60)
camrearfull = camera('cam_rear_full', (-7.5, -12.0, 3.4), (0.0, -0.5, 2.0), lens=35)
camcab = camera('cam_cab', (0.0, -4.8, 2.9), (0.0, -2.6, 2.6), lens=20)
camsidefull = camera('cam_side_full', (-30.0, 0.95, 2.0), (0.0, 0.95, 2.0), ortho=15.5)
camback = camera('cam_backhead', (0.0, -4.75, 2.65), (0.0, -2.73, 2.55), lens=21)
camdrv = camera('cam_driver', (-0.95, -3.45, 2.75), (-0.2, -2.6, 2.45), lens=19)
camfire = camera('cam_fireman', (0.95, -3.95, 2.75), (0.3, -2.7, 2.4), lens=19)
cl = bpy.data.lights.new('cablamp', 'POINT')
cl.energy = 120
cl.shadow_soft_size = 0.15
clo = bpy.data.objects.new('cablamp', cl)
scene.collection.objects.link(clo)
clo.location = (0, -4.45, 3.45)
cf = bpy.data.lights.new('cabfill', 'AREA')
cf.energy = 150
cf.size = 1.8
cfo = bpy.data.objects.new('cabfill', cf)
scene.collection.objects.link(cfo)
cfo.location = (0, -4.6, 3.2)
cfo.rotation_euler = (Vector((0, -2.7, 2.5)) - cfo.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, '5AT_running_gear.blend'))   # re-save with cameras + lights
READINGS = dict(boiler_pressure=0.82, steam_chest=0.55, speedometer=0.3, brake_duplex=0.5, brake_cylinder=0.08,
                oil_level=0.7, steam_temp=0.86)
if RENDER in ('all', 'cab', 'cabsweep'):
    for nd in cab.NEEDLES_OUT:
        if nd['name'] in READINGS:
            bpy.data.objects[nd['object']].rotation_euler = (0, radians(270 * READINGS[nd['name']]), 0)
if RENDER in ('all', 'cab'):
    render(camback, os.path.join(OUT, 'cab_backhead.png'), 1600, 1000)
    render(camdrv, os.path.join(OUT, 'cab_driver_view.png'), 1600, 1000)
    render(camfire, os.path.join(OUT, 'cab_fireman_view.png'), 1600, 1000)
    cambell = camera('cam_bell', (-1.7, 9.4, 2.05), (0.0, 6.55, 1.8), lens=40)
    render(cambell, os.path.join(OUT, 'bell_front.png'), 1400, 1000)
if RENDER in ('all', 'cabsweep'):
    os.makedirs(os.path.join(OUT, 'sweep'), exist_ok=True)
    ctls = [c for c in cab.CONTROLS]
    fr = 0
    for c in ctls:
        ob = bpy.data.objects[c['object']]
        for t in (0.0, 0.33, 0.66, 1.0, 0.5, 0.0):
            cab.set_control(ob, c, t)
            render(camback if c['name'] not in ('sander', 'headlight_front', 'headlight_rear', 'cab_light', 'reverser', 'reverser_pointer', 'train_brake', 'independent_brake') else camdrv,
                   os.path.join(OUT, 'sweep', 's%03d.png' % fr), 800, 500)
            fr += 1
if RENDER in ('all', 'reverser'):
    os.makedirs(os.path.join(OUT, 'rev'), exist_ok=True)
    scene.frame_set(0)
    for ob in bpy.data.objects:
        if ob.animation_data:
            ob.animation_data.action = None          # preview poses are set directly (not saved)
    camrev = camera('cam_rev', (-7.2, 0.6, 1.55), (0.0, 0.6, 1.45), lens=35)
    NR = 120
    for k in range(NR):
        rv = cos(2 * pi * k / NR)
        thR = TH0 - 2 * pi * k / 40
        apply_pose(solve_pose(gear_pair(rv), thR), thR)
        gm = gamma_of(rv)
        for sname in ('R', 'L'):
            pose_only(PARTS[sname]['reverse_arm'], WU, WV, gm)
        F = arm_top(gm)
        ur = F[0] - sqrt(L_REACH ** 2 - (F[1] - Z_SCREW) ** 2)
        pose_only(reach, F[0], F[1], atan2(Z_SCREW - F[1], ur - F[0]))
        render(camrev, os.path.join(OUT, 'rev', 'r%03d.png' % k), 1000, 560, frame=None)
        with open(os.path.join(OUT, 'rev', 'r%03d.txt' % k), 'w') as fh:
            fh.write('%.3f' % rv)
if RENDER in ('all', 'body'):
    render(campaint, os.path.join(OUT, 'body_painting_view.png'), 1600, 1000)
    render(camfront, os.path.join(OUT, 'body_front.png'), 1000, 1000)
    render(camrearfull, os.path.join(OUT, 'body_rear34.png'), 1600, 1000)
    render(camcab, os.path.join(OUT, 'body_cab_inside.png'), 1200, 800)
    render(camsidefull, os.path.join(OUT, 'body_side.png'), 2000, 800)
    track = bpy.data.objects.get('track')
    track.hide_render = True
    render(camside, os.path.join(OUT, 'side_ortho.png'), 1720, 575, transparent=True)
    track.hide_render = False
if RENDER in ('all', 'tender'):
    for nm, loc, tgt, lens_, w_, h_ in (
            ('tender_rear34', (-5.2, -19.5, 3.4), (0.0, -11.5, 1.9), 32, 1600, 1000),
            ('tender_front34', (4.6, -1.6, 3.6), (0.3, -6.2, 2.1), 28, 1600, 1000),
            ('train_side', (-26.0, -3.5, 2.2), (0.0, -3.5, 2.0), 35, 2400, 800),
            ('train_painting', (-6.2, 14.5, 1.3), (0.2, -1.5, 2.1), 38, 1600, 1000),
            ('tender_vestibule', (0.35, -4.2, 2.65), (0.0, -5.6, 2.2), 24, 1400, 1000),
            ('tender_bogie', (-3.2, -9.6, 1.0), (-0.9, -12.2, 0.75), 32, 1400, 900),
            ('tender_deck', (2.4, -10.0, 5.2), (0.0, -13.0, 3.1), 30, 1400, 900)):
        render(camera('cam_' + nm, loc, tgt, lens=lens_), os.path.join(OUT, nm + '.png'), w_, h_)
    camtside = camera('cam_tender_ortho', (-12.0, 0.95 - 6.4, 1.98), (0.0, 0.95 - 6.4, 1.98), ortho=1720 * 7.72 / 1000)
    track = bpy.data.objects.get('track')
    track.hide_render = True
    render(camtside, os.path.join(OUT, 'tender_side_ortho.png'), 1720, 575, transparent=True)
    track.hide_render = False
if RENDER in ('all', 'stills'):
    render(cam34, os.path.join(OUT, 'still_34.png'), 1600, 900)
    render(camlow, os.path.join(OUT, 'still_low.png'), 1600, 900, frame=9)
    render(camvg, os.path.join(OUT, 'still_valvegear.png'), 1600, 900)
    render(camrear, os.path.join(OUT, 'still_rear34.png'), 1600, 900)
    # side ortho matched to drawing scale (7.72 mm/px)
    track = bpy.data.objects.get('track')
    track.hide_render = True
    render(camside, os.path.join(OUT, 'side_ortho.png'), 1720, 575, transparent=True)
    track.hide_render = False
if RENDER in ('all', 'contact'):
    os.makedirs(os.path.join(OUT, 'contact'), exist_ok=True)
    for i in range(8):
        render(camclose, os.path.join(OUT, 'contact', 'c%d.png' % i), 800, 450, frame=i * NFR // 8)
if RENDER in ('all', 'anim'):
    os.makedirs(os.path.join(OUT, 'anim'), exist_ok=True)
    for fr in range(NFR):
        render(cam34, os.path.join(OUT, 'anim', 'f%03d.png' % fr), 960, 540, frame=fr)
print('DONE')
