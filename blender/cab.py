"""5AT cab interior: backhead fittings, gauges (separate needles), controls
(separate objects, origin = pivot), seats.  Driver LEFT (x<0), fireman RIGHT.
Every control is listed in CONTROLS with its DV mapping, axis and travel;
build() writes that list to controls.json next to the renders.

Conventions (for the DV/CCL build):
- object origin = pivot; rest pose (identity rotation) = control value 0
- 'axis' is the object's LOCAL rotation axis ('X','Y','Z'); travel in degrees
  (or mm for 'slide'); positive = increasing value.
- gauge needles: identity = zero reading, rotate about local Y (face normal),
  'sweep' degrees for full scale. Water columns scale local Z 0..1.
"""
import bpy
import bmesh
import json
from math import sin, cos, pi, radians
from mathutils import Matrix, Vector
from geo import Part, finish, rect_section

U_BH = -2730.0           # backhead face (cab side)
Z_FLOOR = 1400.0
CABINET_LIFT = 550.0     # mm; main breaker 1.52 m above actual cab floor


def torus_y(p, R, rr, m, seg=32, rseg=8, y=0.0):
    prof = [(y + rr * cos(2 * pi * k / rseg), R + rr * sin(2 * pi * k / rseg)) for k in range(rseg)]
    p.lathe(prof, m, axis='Y', seg=seg, closed=True, nocap=True)   # handwheels are seen close up


def handwheel(p, R, m_rim, m_hub, spokes=4, rr=None, y=0.0, knob=False):
    """handwheel in the local XZ plane, axis local Y, at local y."""
    rr = rr or max(8.0, R * 0.09)
    torus_y(p, R, rr, m_rim, y=y)
    p.cyl(y - 22, y + 22, R * 0.22, m_hub, axis='Y', seg=20)
    for k in range(spokes):
        a = 2 * pi * k / spokes + pi / 4
        M = Matrix.Translation((0, y, 0)) @ Matrix.Rotation(-a, 4, 'Y')
        p.box(R * 0.18, R - rr * 0.5, -rr * 0.55, rr * 0.55, -rr * 0.7, rr * 0.7, m_rim, M=M)
    if knob:
        p.cyl(y - 90, y - 10, rr * 1.4, m_hub, axis='Y', seg=16, M=Matrix.Translation((R * 0.82, 0, 0)))


def gauge_body(p, x, z, r, m_case, m_face, m_bezel, ticks=12, sweep=270.0, red=None, m_red=None, depth=70):
    """static dial on the backhead plane, face toward -Y."""
    y0 = U_BH
    T = Matrix.Translation((x, 0, z))
    p.lathe([(y0, 0.1), (y0, r), (y0 - depth + 12, r), (y0 - depth + 12, 0.1)], m_case, axis='Y', seg=40, closed=True, M=T)
    p.lathe([(y0 - depth + 13, 0.1), (y0 - depth + 13, r * 0.92), (y0 - depth + 11, r * 0.92), (y0 - depth + 11, 0.1)],
            m_face, axis='Y', seg=40, closed=True, M=T)
    p.lathe([(y0 - depth + 14, r * 0.9), (y0 - depth - 4, r * 0.95), (y0 - depth - 4, r * 1.04), (y0 - depth + 14, r * 1.04)],
            m_bezel, axis='Y', seg=40, closed=True, M=T)
    a0 = radians(-135)
    for k in range(ticks + 1):
        a = a0 + radians(sweep) * k / ticks
        L = r * (0.16 if k % 2 == 0 else 0.09)
        M = T @ Matrix.Translation((0, y0 - depth + 9, 0)) @ Matrix.Rotation(a, 4, 'Y')   # +Y rot = clockwise seen from cab
        p.box(-3 if k % 2 else -5, 3 if k % 2 else 5, -2, 2, r * 0.86 - L, r * 0.86, m_case if k % 2 else m_case, M=M)
    if red is not None:
        a = a0 + radians(sweep) * red
        M = T @ Matrix.Translation((0, y0 - depth + 8, 0)) @ Matrix.Rotation(a, 4, 'Y')
        p.box(-7, 7, -2, 2, r * 0.6, r * 0.88, m_red, M=M)
    return y0 - depth + 6          # needle plane


CONTROLS = []
NEEDLES = []


def build(COLL, M, outdir=None):
    B, K, BR, DK, GL = M['blue'], M['black'], M['bright'], M['dark'], M['glass']
    BRASS, FACE, RED, WOOD, LEATH, WATER = M['brass'], M['face'], M['red'], M['wood'], M['leather'], M['water']
    cc = COLL['cab']
    out = {}

    # ------------------------------------------------------------ static fittings
    f = Part()
    # steam manifold (fountain) across top of backhead
    f.lathe([(-420, 55), (420, 55)], BRASS, axis='X', seg=24, closed=False, M=Matrix.Translation((0, U_BH - 80, 3420)))
    f.cyl(U_BH - 80, U_BH + 5, 70, BRASS, axis='Y', seg=24, M=Matrix.Translation((0, 0, 3420)))
    for x in (-260, 0, 260):                                   # compressor / lubricator / dynamo valve bodies
        f.cyl(3420, 3500, 34, BRASS, axis='Z', seg=16, M=Matrix.Translation((x, U_BH - 80, 0)))
    # water gauges (2) with protector frames
    for x in (-330, 330):
        f.box(x - 45, x + 45, U_BH - 60, U_BH, 2480, 2520, BRASS)
        f.box(x - 45, x + 45, U_BH - 60, U_BH, 2960, 3000, BRASS)
        f.cyl(2520, 2960, 17, GL, axis='Z', seg=16, M=Matrix.Translation((x, U_BH - 32, 0)))
        for dx in (-38, 38):
            f.box(x + dx - 5, x + dx + 5, U_BH - 72, U_BH - 62, 2520, 2960, BRASS)
        f.cyl(U_BH - 110, U_BH - 60, 18, BRASS, axis='Y', seg=12, M=Matrix.Translation((x + 60, 0, 2500)))   # test cock
    # sight hole (oil firing: no firehole door) + burner/atomiser pipework
    f.lathe([(U_BH - 40, 120), (U_BH + 5, 120), (U_BH + 5, 75), (U_BH - 40, 75)], K, axis='Y', seg=32, closed=True,
            M=Matrix.Translation((0, 0, 1800)))
    f.cyl(U_BH - 8, U_BH - 2, 75, M['glow'], axis='Y', seg=24, M=Matrix.Translation((0, 0, 1800)))
    # valve bodies on the backhead (spindle housings) for the handwheels
    VALVES = dict(blower=(470, 3080), oil_burner=(430, 2060), atomiser=(700, 2060), feedpump=(650, 2720),
                  reg_box=(-300, 3050))
    for x, z in VALVES.values():
        f.cyl(U_BH - 70, U_BH + 2, 42, BRASS, axis='Y', seg=20, M=Matrix.Translation((x, 0, z)))
    # gauges
    nb = gauge_body(f, 0, 3130, 175, BRASS, FACE, BRASS, ticks=14, red=305 / 350, m_red=RED)
    NEEDLES.append(('boiler_pressure', (0, nb, 3130), 175, 'boiler.PRESSURE', '0..350 psi (24.1 bar), red line 305 psi'))
    for nm, x, z, r, port, note in (
            ('steam_chest', -300, 3200, 105, 'steamEngine.STEAM_CHEST_PRESSURE', '0..350 psi'),
            ('speedometer', -650, 3100, 120, 'traction.WHEEL_SPEED_KMH_EXT_IN', '0..200 km/h'),
            ('brake_duplex', -650, 2720, 105, 'brake pipe / main reservoir', '0..10 bar'),
            ('brake_cylinder', -650, 2440, 85, 'brake cylinder', '0..6 bar'),
            ('oil_level', 260, 3200, 90, 'oil.NORMALIZED (tender fuel)', '0..1'),
            ('steam_temp', 700, 3200, 80, 'decor (superheat pyrometer)', '0..500 C')):
        np_ = gauge_body(f, x, z, r, BRASS if nm != 'speedometer' else K, FACE, BRASS, ticks=10)
        NEEDLES.append((nm, (x, np_, z), r, port, note))
    # driver's console: brake valve pedestal
    f.box(-380, -220, -3080, -2920, Z_FLOOR, 2120, K)
    f.cyl(2120, 2200, 90, K, axis='Z', seg=24, M=Matrix.Translation((-300, -3000, 0)))       # train brake valve body
    f.cyl(2120, 2160, 70, K, axis='Z', seg=24, M=Matrix.Translation((-300, -3170, 0)))
    f.box(-380, -220, -3250, -3080, Z_FLOOR, 2120, K)
    f.box(-450,-300,-3010,-2985,1885,2010,K)  # supported brake-cutout bracket
    # reverser pedestal + cut-off scale
    f.box(-1110, -990, -2890, -2810, Z_FLOOR, 2280, K)
    f.cyl(-2930, -2560, 45, BR, axis='Y', seg=16, M=Matrix.Translation((-1050, 0, 2300)))     # screw housing (nut + reach rod inside)
    f.box(-1010, -985, -2880, -2820, 2000, 2260, FACE)                                    # cut-off scale plate
    for k in range(9):
        f.box(-990, -984, -2880, -2860, 2015 + k * 28.75, 2018 + k * 28.75, K)
    # reach rod from reverser forward through the cab front (to the weighshaft)
    # light switch panel on left cab wall
    f.box(-1275, -1255, -4110, -3600, 2250, 2450, K)
    # seats (wall-mounted, over the splashers), footrests
    for sx in (1, -1):
        f.box(min(sx * 790, sx * 1180), max(sx * 790, sx * 1180), -3560, -3180, 1960, 2030, LEATH)
        f.box(min(sx * 1180, sx * 1260), max(sx * 1180, sx * 1260), -3560, -3180, 1960, 2450, LEATH)     # backrest on wall
        f.box(min(sx * 1240, sx * 1275), max(sx * 1240, sx * 1275), -3520, -3220, 1700, 2000, K)         # wall bracket
        f.box(min(sx * 900, sx * 1100), max(sx * 900, sx * 1100), -3100, -2900, 1650, 1670, K)           # footrest
    # (reach rod is now an animated part, see build_running_gear.py)
    # cab lamp + gauge lamp housings
    # Solid rear roof section: keep the hatch aperture clear, with a real mount.
    f.cyl(3760, 3794, 30, K, axis='Z', seg=16, M=Matrix.Translation((0, -4450, 0)))
    f.cyl(3700, 3760, 90, BR, axis='Z', seg=20, M=Matrix.Translation((0, -4450, 0)))
    f.cyl(3640, 3700, 75, M['lens'], axis='Z', seg=20, M=Matrix.Translation((0, -4450, 0)))
    out['fittings'] = finish(f, 'cab_fittings', bevel=0, coll=cc)

    # ------------------------------------------------------------ needles (separate, origin at dial centre)
    for nm, (x, y, z), r, port, note in NEEDLES:
        p = Part()
        # identity = pointing at zero (-135 deg, i.e. lower-left), rotates about local Y
        a0 = radians(-135)
        Mn = Matrix.Rotation(a0, 4, 'Y')
        p.box(-4, 4, -3, 3, -r * 0.15, r * 0.82, RED, M=Mn)
        p.cyl(-6, 6, r * 0.08, K, axis='Y', seg=16)
        ob = finish(p, 'needle_' + nm, coll=cc)
        ob.location = (x / 1000, y / 1000, z / 1000)
        NEEDLES_OUT.append(dict(name=nm, object=ob.name, port=port, scale=note, axis='Y', sweep_deg=270,
                                pivot_mm=[x, y, z]))
    # water columns (scale Z 0..1)
    for x in (-330, 330):
        p = Part()
        p.cyl(0, 440, 13, WATER, axis='Z', seg=12)
        ob = finish(p, 'water_column_%s' % ('L' if x < 0 else 'R'), coll=cc)
        ob.location = (x / 1000, (U_BH - 32) / 1000, 2520 / 1000)
        ob.scale = (1, 1, 0.6)
        NEEDLES_OUT.append(dict(name=ob.name, object=ob.name, port='boiler.WATER_LEVEL_NORMALIZED', axis='scaleZ',
                                scale='0..1 of visible glass', pivot_mm=[x, U_BH - 32, 2520]))

    # ------------------------------------------------------------ controls
    def control(name, dv, kind, axis, rng, loc, part, note='', notches=None):
        ob = finish(part, 'ctl_' + name, coll=cc)
        ob.location = (loc[0] / 1000, loc[1] / 1000, loc[2] / 1000)
        CONTROLS.append(dict(name=name, object=ob.name, dv=dv, kind=kind, axis=axis, travel=list(rng),
                             pivot_mm=list(loc), note=note, notches=notches))
        out['ctl_' + name] = ob
        return ob

    # regulator: lever swinging in the backhead plane (axis Y), closed = pointing down-left
    p = Part()
    p.cyl(-20, 30, 55, BR, axis='Y', seg=24)
    p.box(-25, 25, -45, -15, -380, 0, BR, M=Matrix.Rotation(radians(70), 4, 'Y'))
    p.cyl(-160, -40, 32, WOOD, axis='Y', seg=16, M=Matrix.Rotation(radians(70), 4, 'Y') @ Matrix.Translation((0, 0, -380)))
    control('regulator', 'throttle (throttle.EXT_IN)', 'lever', 'Y', (0, 65), (-300, U_BH - 90, 3050), p,
            'pull up/right to open; multiple-valve regulator', notches=21)
    # reverser screw wheel (axis Y), many turns
    p = Part()
    handwheel(p, 175, BR, BR, spokes=3, rr=16, knob=True)
    control('reverser', 'reverser (reverser.CONTROL_EXT_IN)', 'wheel', 'Y', (-1080, 1080), (-1050, -2950, 2300), p,
            'screw reverser: designed for +/-3 turns (full rev..full fwd). DV hinge limit is +/-177 deg, '
            'so the CCL build must map value to wheel spin (or use +/-170 deg); cut-off pointer slides on the scale', notches=41)
    # cut-off indicator pointer (slides in Z with reverser)
    p = Part()
    p.box(-6, 10, -30, 30, -4, 4, RED)
    control('reverser_pointer', 'follows reverser (indicator)', 'slide', 'Z', (-115, 115), (-975, -2850, 2130), p,
            'linear: -115 mm full reverse .. +115 mm full forward')
    # train brake valve handle (axis Z)
    p = Part()
    p.cyl(0, 40, 35, BR, axis='Z', seg=16)
    p.box(-15, 15, -300, 0, 10, 35, BR)
    p.cyl(-10, 70, 22, K, axis='Z', seg=12, M=Matrix.Translation((0, -300, 25)))
    control('train_brake', 'trainBrake (brake.EXT_IN)', 'lever', 'Z', (0, 110), (-300, -3000, 2200), p,
            'native self-lapping: release 0 .. proportional service .. full service 110; holds selected pressure automatically', notches=11)
    p = Part()
    p.cyl(0, 35, 30, BR, axis='Z', seg=16)
    p.box(-12, 12, -230, 0, 8, 30, BR)
    p.cyl(-8, 60, 18, K, axis='Z', seg=12, M=Matrix.Translation((0, -230, 20)))
    control('independent_brake', 'independent (indBrake.EXT_IN)', 'lever', 'Z', (0, 90), (-300, -3170, 2160), p,
            'release 0 .. full application 90', notches=11)
    # Brake cutout beside the driver's brake pedestal: positive quarter-turn shutoff.
    p = Part()
    p.cyl(-18,18,22,BR,axis='Y',seg=16)
    p.box(-10,10,-26,-18,0,85,RED)
    control('brake_cutout','brakeCutout.EXT_IN','switch','Y',(0,90),(-420,-3030,1970),p,'click to isolate/enable the train brake',notches=2)
    # whistle lever (axis X), pull down
    p = Part()
    p.cyl(-25, 25, 18, BR, axis='X', seg=12)
    p.box(-12, 12, -260, 0, -12, 12, BR)
    p.cyl(-20, 20, 24, WOOD, axis='X', seg=12, M=Matrix.Translation((0, -260, 0)))
    control('whistle', 'horn (whistle.EXT_IN), spring return', 'lever', 'X', (0, 30), (-640, U_BH - 60, 3420), p,
            'pull handle down/back; spring-return')
    # cylinder cocks (axis X)
    p = Part()
    p.cyl(-20, 20, 22, BR, axis='X', seg=12)
    p.box(-10, 10, -240, 0, -10, 10, BR)
    p.cyl(-16, 16, 22, K, axis='X', seg=12, M=Matrix.Translation((0, -240, 0)))
    control('cylinder_cocks', 'cocks (cylinderCock.EXT_IN)', 'lever', 'X', (0, 60), (-480, U_BH - 40, 1760), p,
            'closed 0 .. open 60')
    # sander foot pedal (axis X)
    p = Part()
    p.box(-70, 70, -220, 0, 0, 18, K)
    p.box(-70, 70, -230, -210, 0, 40, K)
    ped = control('sander', 'sander (sander.CONTROL_EXT_IN)', 'pedal', 'X', (0, 12), (-470, -3050, Z_FLOOR + 30), p,
                  'air sanding foot pedal (P 24.1); object rest rotation X=-12 deg (toe up), pressed = flat')
    ped.rotation_euler = (radians(-12), 0, 0)
    # light switches (axis X, on wall panel)
    for i, (nm, dv) in enumerate((('headlight_front', 'headlightsFront'), ('cab_light', 'cabLight'),
                                  ('warning_buzzer', 'bell (ControlType 15) -> ElectricBell -> modern warning buzzer sound'),
                                  ('wipers', 'wipers (DVControlType.Wipers; WipersSimControlInputProxy -> WiperControllerProxy, 4 speeds)'),
                                  ('compressor', 'steam compressor admission (compressorControl.EXT_IN; native pressure governor, no battery)'))):
        p = Part()
        p.cyl(0, 30, 28, K, axis='X', seg=16)
        p.box(0, 45, -8, 8, -24, 24, BR)
        if nm.startswith('headlight'):
            control(nm, dv + ' (combined direction/intensity; native decoder)', 'rotary', 'X', (-90, 90), (-1255, -4060 + i * 80, 2350), p,
                    'rear full -90 / rear dipped -60 / rear markers -30 / off 0 / front markers +30 / front dipped +60 / front full +90; opposite end red', notches=7)
        else:
            control(nm, dv, 'rotary', 'X', (0, 90), (-1255, -4060 + i * 80, 2350), p, 'off 0 .. on 90')
    # fireman's side handwheels on the backhead (axis Y)
    for nm, dv, (x, z), R, note in (
            ('blower', 'blower (blower.EXT_IN)', VALVES['blower'], 78, ''),
            ('oil_burner', 'oilValve (ExternalControl -> CCL stoker CONTROL), HUD dynamic-brake slot', VALVES['oil_burner'], 110,
             'oil firing valve (ALCo 1610 OilFiringCfg.ValveId); sets the firing rate'),
            ('atomiser', 'atomizerValve (ExternalControl -> atomizer.OUT), HUD Gearbox A slot, 5 notches', VALVES['atomiser'], 80,
             'atomiser strength (ALCo 1610 OilFiringCfg.AtomizerValveId; LocoControlsReader.gearboxA): burner idles below 2 bar atomiser'),
            ('feed_pump', 'injector (injector.EXT_IN)', VALVES['feedpump'], 90, 'KP4 feed-pump steam valve (P 15)')):
        p = Part()
        handwheel(p, R, M['red'] if nm in ('oil_burner',) else BR, BR, spokes=4)
        control(nm, dv, 'wheel', 'Y', (0, 720), (x, U_BH - 95, z), p, note + ' travel 2 turns closed->open',
                notches=5 if nm == 'atomiser' else None)
    # manifold valves (small wheels, axis Z on top of the manifold)
    # No decorative steam-heat wheel: all displayed manifold wheels are operable.
    for nm, dv, x in (('lubricator', 'lubricator (lubricatorControl.EXT_IN)', 0),
                      ('dynamo', 'dynamo (dynamoControl.EXT_IN) = turbo-generator steam valve; charges the battery', 260)):
        p = Part()
        handwheel(p, 55, BR, BR, spokes=3, rr=7)
        bpy_ob = control(nm, dv, 'wheel', 'Y', (0, 360), (x, U_BH - 80, 3525), p, '1 turn; wheel horizontal')
        bpy_ob.rotation_euler = (radians(90), 0, 0)       # wheel lies flat; its local Y points up
        CONTROLS[-1]['note'] += '; object rest rotation X=+90 deg (local Y = up)'
    # levers low on the backhead (axis X)
    for nm, dv, x, z, rng in (('damper', 'damper (damper.EXT_IN) = burner air register', 300, 1640, (0, -70)),
                              ('blowdown', 'blowdown (blowdown.EXT_IN)', 560, 1600, (0, -60))):
        p = Part()
        p.cyl(-20, 20, 22, BR, axis='X', seg=12)
        p.box(-10, 10, -260, 0, -10, 10, BR)
        p.cyl(-16, 16, 22, M['red'] if nm == 'blowdown' else K, axis='X', seg=12, M=Matrix.Translation((0, -260, 0)))
        control(nm, dv, 'lever', 'X', rng, (x, U_BH - 40, z), p)
    # sight-hole cover (fireDoor) hinged at top (axis X)
    p = Part()
    p.box(-115, 115, -18, 0, -230, 0, K)
    p.cyl(-115, 115, 12, BR, axis='X', seg=12)
    control('sight_hole', 'fireDoor (fireboxDoor.EXT_IN) = burner sight-hole cover', 'flap', 'X', (0, -80), (0, U_BH - 50, 1920), p,
            'oil-fired: replaces the firehole door')
    # Ignition push-button (spring return). Unity binds firebox.IGNITION_EXT_IN;
    # the separate native Shovel action supplies the priming oil dose.
    f2 = Part()
    f2.cyl(U_BH - 45, U_BH + 2, 42, BRASS, axis='Y', seg=20, M=Matrix.Translation((215, 0, 1975)))
    p = Part()
    p.cyl(-40, 0, 26, RED, axis='Y', seg=20)
    p.cyl(-48, -40, 30, RED, axis='Y', seg=20)
    control('ignition_spray', 'firebox.IGNITION_EXT_IN (ignite only; Shovel separately primes oil)', 'button', 'Y',
            (0, 14), (215, U_BH - 45, 1975), p, 'push (towards +Y) 14 mm, spring return; ignition only')
    out['fittings2'] = finish(f2, 'cab_fittings_extra', coll=cc)
    # DV 'bell' = modern warning buzzer: no external geometry, just an audio source marker inside the nose
    mk = bpy.data.objects.new('audio_buzzer', None)
    mk.empty_display_type = 'SPHERE'
    mk.empty_display_size = 0.08
    COLL['body'].objects.link(mk)
    mk.location = (0, 6.55, 1.30)
    ANIMATED.append(dict(name='buzzer_audio', object='audio_buzzer', kind='audio_source',
                         driven_by='bell.BELL_NORMALIZED -> buzzer loop (LayeredAudio); empty transform inside the front fairing'))
    # Multi-turn valves use native CCL Screw controls on their visible wheels.
    # ---------------- electrical cabinet behind the driver (rear wall): opening door, battery isolator, MCBs, fuses
    UI = -5000.0 + 25
    ec = Part()
    ec.box(-1180, -560, UI, UI + 8, 1950, 2560, M['grey'])                          # back
    for x0, x1 in ((-1180, -1170), (-570, -560)):
        ec.box(x0, x1, UI, UI + 130, 1950, 2560, M['grey'])                         # sides
    for z0, z1 in ((1950, 1960), (2550, 2560)):
        ec.box(-1180, -560, UI, UI + 130, z0, z1, M['grey'])                         # top / bottom
    for zr in (2400, 2250):
        ec.box(-1150, -800, UI + 8, UI + 20, zr - 18, zr + 18, BR)                  # DIN rails
    for k in range(7):                                                               # MCB bodies (3 real + 4 dummy)
        x = -1130 + 46 * k
        ec.box(x - 18, x + 18, UI + 20, UI + 65, 2360, 2440, M['white'])
    for k in range(6):                                                               # cartridge fuse holders (dummy)
        x = -1130 + 55 * k
        ec.box(x - 20, x + 20, UI + 20, UI + 50, 2205, 2295, K)
        ec.cyl(x - 12, x + 12, 9, M['white'], axis='X', seg=10, M=Matrix.Translation((0, UI + 58, 2250)))
    for k in range(4):                                                               # dummy toggles
        x = -1120 + 70 * k
        ec.box(x - 22, x + 22, UI + 8, UI + 30, 2050, 2110, K)
        ec.box(x - 4, x + 4, UI + 30, UI + 55, 2085, 2105, BR)
    ec.lathe([(UI + 8, 0.1), (UI + 8, 85), (UI + 30, 85), (UI + 30, 0.1)], M['yellow'], axis='Y', seg=24, M=Matrix.Translation((-680, 0, 2330)))
    ec.box(-1150, -820, UI + 8, UI + 11, 2470, 2510, M['white'])                     # label strip
    ec.cyl(2560, 3560 - CABINET_LIFT, 16, M['grey'], axis='Z', seg=10, M=Matrix.Translation((-1150, UI + 60, 0)))   # conduit to roof
    bmesh.ops.translate(ec.bm, verts=ec.bm.verts, vec=Vector((0, 0, CABINET_LIFT)))
    finish(ec, 'cab_electrical_cabinet', coll=cc)
    # battery isolator (DV main breaker), rotary, axis local Y (cabinet normal)
    p = Part()
    p.cyl(0, 22, 40, M['red'], axis='Y', seg=20)
    p.box(-90, 90, 0, 26, -18, 18, M['red'])
    control('battery_breaker', 'MAIN battery breaker (IndependentFuses MAIN; InteractableFuseFeederProxy) - like the DV diesels',
            'rotary', 'Y', (0, 90), (-680, UI + 30, 2330 + CABINET_LIFT), p, 'off 0 (bar horizontal) .. on 90 (vertical); inside the cabinet')
    for k, (nm, fid) in enumerate((('fuse_lights', 'LIGHTS'), ('fuse_compressor', 'AUX'), ('fuse_buzzer', 'BUZZER'))):
        p = Part()
        p.box(-5, 5, 0, 22, -4, 14, K)
        control(nm, 'fuse %s (InteractableFuseFeederProxy)' % fid, 'lever', 'X', (0, -120), (-1130 + 46 * k, UI + 65, 2400 + CABINET_LIFT), p,
                'MCB toggle: up = on (0), down = off (-120)')
    # cabinet door (hinged on the outboard edge) with battery voltmeter + lamps
    p = Part()
    p.box(0, 620, -6, 0, 1955, 2555, M['grey'])
    p.lathe([(0, 0.1), (0, 62), (14, 62), (14, 0.1)], K, axis='Y', seg=24, M=Matrix.Translation((460, 0, 2440)))
    p.lathe([(14, 0.1), (14, 52), (16, 52), (16, 0.1)], M['face'], axis='Y', seg=24, M=Matrix.Translation((460, 0, 2440)))
    for x, mm in ((390, M['lens']), (530, M['red'])):
        p.cyl(0, 14, 14, mm, axis='Y', seg=12, M=Matrix.Translation((x, 0, 2080)))
    p.box(120, 500, 0, 3, 2180, 2230, M['white'])
    p.box(560, 600, 0, 40, 2200, 2240, BR)                                           # handle
    door = finish(p, 'cab_electrical_door', coll=cc)
    door.location = (-1.180, (UI + 137) / 1000, CABINET_LIFT / 1000)
    ANIMATED.append(dict(name='electrical_cabinet_door', object=door.name, kind='door', axis='Z', travel=[0, 90],
                         pivot_mm=[-1180, UI + 137, CABINET_LIFT], note='hinged on the outboard edge, opens into the cab',
                         dv='U04: Puller/lever SimControl + LoadAnimations clip'))
    p = Part()
    p.box(-2, 2, -2, 2, -6, 44, RED)
    nd = finish(p, 'needle_battery_volts', coll=cc)
    nd.parent = door
    nd.location = (0.460, 0.017, 2.440)
    nd.rotation_euler = (0, radians(-60), 0)
    NEEDLES_OUT.append(dict(name='battery_volts', object=nd.name, port='battery.VOLTAGE_NORMALIZED', axis='Y', sweep_deg=120,
                            scale='0..1', pivot_mm=[-720, UI + 153, 2440 + CABINET_LIFT], note='child of the cabinet door; rest rotation Y=-60'))

    # handbrake: pillar on the fireman's side just ahead of the side door, DV wheel facing into the cab
    HBX, HBU, HBZ = 1060.0, -3800.0, 2250.0
    p = Part()
    p.cyl(1400, HBZ - 40, 34, K, axis='Z', seg=16, M=Matrix.Translation((HBX, HBU, 0)))               # pillar
    p.cyl(1400, 1430, 80, K, axis='Z', seg=16, M=Matrix.Translation((HBX, HBU, 0)))                   # floor flange
    p.cyl(HBX - 90, HBX + 40, 50, K, seg=16, M=Matrix.Translation((0, HBU, HBZ)))                     # bearing head
    p.box(HBX - 20, 1275, HBU - 25, HBU + 25, 1900, 1950, K)                                        # stay to the side wall
    finish(p, 'cab_handbrake_pillar', coll=cc)
    p = Part()
    handwheel(p, 170, BR, K, spokes=4, knob=True)
    bmesh.ops.rotate(p.bm, verts=p.bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(radians(-90), 3, 'Z'))   # axis Y -> -X
    control('handbrake', 'handbrake (HandbrakeControl; DV wheel, interactive)', 'wheel', 'X', (-170, 170),
            (HBX - 110, HBU, HBZ), p, 'DV wheel on a pillar, fireman side ahead of the door; full DV hinge range')
    CONTROLS[-1]['interactive'] = True

    import body as _b
    ANIMATED.extend(_b.ANIM_PARTS)
    if outdir:
        with open(outdir + '/controls.json', 'w') as fh:
            json.dump(dict(controls=CONTROLS, indicators=NEEDLES_OUT, animated=ANIMATED, windows=_b.WINDOWS, lamps=_b.LAMPS,
                           electrics='see HYBRID_ELECTRICS.md',
                           reverser_rig=REV_RIG,
                           conventions=__doc__), fh, indent=1)
    return out


NEEDLES_OUT = []
ANIMATED = []
REV_RIG = {}


def set_control(ob, ctl, t):
    """pose a control / animated part at fraction t of its travel (previews).
    Rotation or slide is about/along the object's LOCAL axis from its rest pose."""
    a, b = ctl['travel']
    v = a + (b - a) * t
    if '_rest' not in ob:
        ob['_rest'] = [c for row in ob.matrix_basis for c in row]
    from mathutils import Matrix as _M
    r = ob['_rest']
    R0 = _M([r[0:4], r[4:8], r[8:12], r[12:16]])
    if ctl['kind'] in ('slide', 'button', 'window_slide'):
        d = [0.0, 0.0, 0.0]
        d['XYZ'.index(ctl['axis'])] = v / 1000
        ob.matrix_basis = R0 @ _M.Translation(d)
    else:
        ob.matrix_basis = R0 @ _M.Rotation(radians(v), 4, ctl['axis'])

