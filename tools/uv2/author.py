"""Author the 5AT skins on UV layout 2 from baked geometry buffers.

python author.py <skin> [atlas,...] [out_root]
skins: WardaleService WardaleHardWorked DVRTMaintained DVRTWorkhorse SharedCab

Everything is evaluated per texel from car-space position, normal, material class,
part name, occlusion and edge data, so paint, lining, wear and deposits are
continuous across UV seams and sit where the machine would put them.
Outputs per atlas: 5AT_<atlas>_albedo.png (sRGB), _metallic.png (R gamma-encoded
metallic for Skin Manager, G 255, A linear smoothness), _normal.png (tangent, OpenGL).
"""
import sys, json, time
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gbuf

ROOT = gbuf.ROOT
SIZE = gbuf.SIZE
L = gbuf.LEGEND
SEED = 5


def srgb2lin(c):
    c = np.asarray(c, np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin2srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


# ----------------------------------------------------------------------------- noise
def vnoise(p, seed=0):
    """Smooth 3D value noise in [-1,1]; p already scaled (float32 n x 3). 32-bit hashing."""
    g = np.floor(p); f = (p - g).astype(np.float32)
    gi = g.astype(np.int32).view(np.uint32)
    f = f * f * f * (f * (f * 6 - 15) + 10)
    hx = [gi[:, 0] * np.uint32(73856093), (gi[:, 0] + np.uint32(1)) * np.uint32(73856093)]
    hy = [gi[:, 1] * np.uint32(19349663), (gi[:, 1] + np.uint32(1)) * np.uint32(19349663)]
    hz = [gi[:, 2] * np.uint32(83492791), (gi[:, 2] + np.uint32(1)) * np.uint32(83492791)]
    wx = [1 - f[:, 0], f[:, 0]]; wy = [1 - f[:, 1], f[:, 1]]; wz = [1 - f[:, 2], f[:, 2]]
    s = np.uint32((SEED * 2654435761 + seed * 40503) & 0xffffffff)
    res = np.zeros(len(p), np.float32)
    for ix in (0, 1):
        for iy in (0, 1):
            hxy = hx[ix] ^ hy[iy]; wxy = wx[ix] * wy[iy]
            for iz in (0, 1):
                h = hxy ^ hz[iz] ^ s
                h ^= h >> np.uint32(13); h *= np.uint32(1274126177); h ^= h >> np.uint32(16)
                res += ((h & np.uint32(65535)).astype(np.float32) * np.float32(1 / 32767.5) - 1) * (wxy * wz[iz])
    return res


from concurrent.futures import ThreadPoolExecutor
POOL = ThreadPoolExecutor(20)


def _fbm(p, scale, octaves, seed, gain, lac, stretch):
    q = p * np.asarray(stretch, np.float32) * np.float32(scale)
    out = np.zeros(len(p), np.float32); amp = 1.0; tot = 0.0
    for o in range(octaves):
        # Rotate each octave so lattice axes never line up into visible grids.
        th = 0.61 * o + 0.37
        c, s = np.cos(th), np.sin(th)
        R = np.array([[c, 0, s], [s * s, c, -s * c], [-s * c, s, c * c]], np.float32)
        out += amp * vnoise(q @ R.T + np.float32(17.3 * o), seed * 31 + o)
        tot += amp; amp *= gain; q = q * np.float32(lac)
    return out / tot


def fbm(p, scale, octaves=4, seed=0, gain=0.5, lac=2.03, stretch=(1, 1, 1)):
    n = len(p)
    if n < 400000: return _fbm(p, scale, octaves, seed, gain, lac, stretch)
    parts = np.array_split(np.arange(n), 40)
    res = POOL.map(lambda ix: _fbm(p[ix[0]:ix[-1] + 1], scale, octaves, seed, gain, lac, stretch), parts)
    return np.concatenate(list(res))


def chequer(a, b, pitch=0.032):
    """Diamond tread plate height (0..1): alternating 45-degree lozenges on a square pitch."""
    u = a / pitch; v = b / pitch
    iu = np.floor(u); iv = np.floor(v); fu = u - iu - .5; fv = v - iv - .5
    flip = ((iu + iv) % 2) * 2 - 1
    r1 = (fu + flip * fv) / 1.414; r2 = (fu - flip * fv) / 1.414
    lo = np.clip(1 - (np.abs(r1) / .30) ** 2 - (np.abs(r2) / .075) ** 2, 0, 1)
    return np.sqrt(lo)


from PIL import ImageDraw, ImageFont
FONT = 'C:/Windows/Fonts/bahnschrift.ttf'


def stencil(text, P, N, centre, side, height, px=48):
    """Anti-aliased text coverage for texels near `centre` on a flat face.
    side: '+x' / '-x' (body sides, read from outside) or '+z' / '-z' (ends)."""
    font = ImageFont.truetype(FONT, px)
    l, t, r, b = font.getbbox(text)
    w, h = r - l + 8, b - t + 8
    im = Image.new('L', (w, h)); ImageDraw.Draw(im).text((4 - l, 4 - t), text, fill=255, font=font)
    a = np.asarray(im, np.float32) / 255
    scale = height / (b - t)                         # metres per text pixel
    ax_ = {'+x': 0, '-x': 0, '+z': 2, '-z': 2}[side]; sgn = 1 if side[0] == '+' else -1
    facing = (N[:, ax_] * sgn > .8) & (np.abs(P[:, ax_] - centre[ax_]) < .06)
    # Viewer's right: +z on the +x side, -z on the -x side; -x on the +z end, +x on the -z end.
    right = {'+x': (2, 1), '-x': (2, -1), '+z': (0, -1), '-z': (0, 1)}[side]
    u = (P[:, right[0]] - centre[right[0]]) * right[1] / scale + w / 2
    v = (centre[1] - P[:, 1]) / scale + h / 2
    ok = facing & (u >= 0) & (u < w - 1) & (v >= 0) & (v < h - 1)
    cov = np.zeros(len(P), np.float32)
    uu = u[ok]; vv = v[ok]; x0 = uu.astype(int); y0 = vv.astype(int); fx = uu - x0; fy = vv - y0
    cov[ok] = (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy) + a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy)
    return cov


def ridge(x, w):
    return np.clip(1 - np.abs(x) / w, 0, 1)


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# ----------------------------------------------------------------------------- materials
# name: (sRGB colour, metallic, smoothness)
BLUE = {
    'paint_blue': ((30, 57, 118), 0, .74), 'paint_orange': ((236, 152, 26), 0, .72),
    'paint_yellow': ((230, 172, 28), 0, .70), 'paint_black': ((24, 25, 26), 0, .55),
    'soot': ((17, 17, 17), 0, .12), 'paint_white': ((206, 208, 204), 0, .55),
    'paint_red': ((150, 26, 20), 0, .62), 'steel_bright': ((176, 176, 172), 1, .66),
    'steel_dark': ((84, 86, 86), .9, .42), 'tyre_steel': ((168, 167, 162), 1, .6),
    'cast_iron': ((58, 58, 57), .55, .26), 'rubber': ((22, 22, 22), 0, .22),
    'cabinet_grey': ((86, 94, 96), 0, .38), 'brass': ((178, 136, 74), 1, .5),
    'cab_interior': ((196, 190, 168), 0, .42), 'wood': ((112, 82, 54), 0, .28),
    'leather': ((60, 34, 22), 0, .35), 'cloth': ((52, 54, 58), 0, .1), 'dial_face': ((235, 232, 220), 0, .4),
}
BLACK = dict(BLUE)
BLACK.update({'paint_blue': ((16, 17, 18), 0, .84), 'paint_orange': ((198, 196, 184), 0, .8),
              'paint_yellow': ((16, 17, 18), 0, .84), 'paint_white': ((196, 198, 194), 0, .6)})

WORKHORSE = dict(BLACK)
WORKHORSE.update({'paint_blue': ((24, 25, 25), 0, .5), 'paint_yellow': ((24, 25, 25), 0, .5), 'paint_orange': ((92, 88, 76), 0, .45)})
SKINS = {
    #                scheme       wear  dust  grime streak soot rust chips oil  fade gloss film dustmix
    'WardaleService':    dict(pal=BLUE,  wear=.2, dust=.3, grime=.4, streak=.2, soot=.3, rust=0, chips=.15, oil=.4, fade=0, gloss=1.0, film=.03, dustmix=.5),
    'WardaleHardWorked': dict(pal=BLUE,  wear=1.0, dust=1.15, grime=1.1, streak=1.2, soot=1.1, rust=1.15, chips=1.2, oil=1.1, fade=.6, gloss=.5, film=.28, dustmix=.72),
    'DVRTMaintained':    dict(pal=BLACK, wear=.18, dust=.25, grime=.35, streak=.15, soot=.25, rust=0, chips=.1, oil=.35, fade=0, gloss=1.0, film=.02, dustmix=.5),
    'DVRTWorkhorse':     dict(pal=WORKHORSE, wear=1.0, dust=1.0, grime=.95, streak=1.0, soot=.9, rust=.7, chips=.8, oil=1.0, fade=.45, gloss=.4, film=.3, dustmix=.8),
    'SharedCab':         dict(pal=BLUE,  wear=.5, dust=.3, grime=.45, streak=0, soot=.35, rust=.1, chips=.35, oil=.45, fade=0, gloss=.9, film=.02, dustmix=.45),
}


def classify_parts(names):
    def group(n):
        n = n.lower()
        for k in ('coupling_rod', 'connecting_rod', 'eccentric_rod', 'radius_rod', 'combination_lever', 'union_link',
                  'valve_spindle', 'crosshead', 'expansion_link', 'lifting_link', 'reverse_arm', 'reach_rod'):
            if k in n: return 'motion'
        if 'wheelset' in n: return 'wheel'
        if n.startswith('chassis'): return 'frame'
        for k in ('boiler_fittings', 'boiler', 'fairing_valance', 'cab_shell', 'smoke_deflectors', 'chimney', 'cab_door',
                  'cab_rear_door', 'roof_hatch', 'tender_body', 'tender_oil_door', 'tender_water_lid', 'tender_battery_door',
                  'tender_oil_filler', 'compressor', 'electrical_equipment', 'battery_box', 'front_lamps', 'tender_rear_lamps',
                  'needle', 'ctl_', 'cab_electrical', 'cab_fittings', 'wiper', 'paintuv', 'window'):
            if k in n: return k.rstrip('_')
        return 'other'
    return [group(n) for n in names]


# ----------------------------------------------------------------------------- authoring
def author(skin, atlas, out_dir):
    t0 = time.time()
    cfg = SKINS[skin]; pal = cfg['pal']; W = cfg['wear']
    d = gbuf.prepare(atlas)
    names = gbuf.mesh_names(); groups = classify_parts(names)
    n = len(d['idx']); P = d['P']; N = d['N']; x, y, z = P[:, 0], P[:, 1], P[:, 2]
    ax = np.abs(x)
    ts_med = float(np.median(d['tsize']))
    hf = lambda f: min(f, 1.0 / (2.8 * ts_med))          # never ask a sheet for detail below ~3 texels
    grp = np.array(['none'] + groups)[np.clip(d['mid'], 0, len(groups))]
    gis = lambda *gs: np.isin(grp, gs)
    cls = d['cls']; cname = np.array(['none'] + [gbuf.NAMES[i] for i in range(1, len(L) + 1)])
    cab_sheet = atlas == 'cab'
    if skin == 'SharedCab' and not cab_sheet: raise SystemExit('SharedCab only authors the cab sheet')

    # Base material per class (primary and anti-aliased secondary class).
    def base_of(cl):
        col = np.zeros((n, 3), np.float32); met = np.zeros(n, np.float32); sm = np.zeros(n, np.float32)
        for name, (c, m, s) in pal.items():
            sel = cl == L[name]
            col[sel] = srgb2lin(c); met[sel] = m; sm[sel] = s
        sel = cl == 0; col[sel] = srgb2lin((60, 62, 62)); sm[sel] = .3
        return col, met, sm
    col, met, sm = base_of(cls)
    col2, met2, sm2 = base_of(d['cls2'])
    f2 = d['frac2'][:, None]
    col = col * (1 - f2) + col2 * f2; met = met * (1 - f2[:, 0]) + met2 * f2[:, 0]; sm = sm * (1 - f2[:, 0]) + sm2 * f2[:, 0]
    defl = gis('smoke_deflectors') & (cls != L['steel_bright'])
    c_, m_, s_ = pal['paint_black'] if pal is not WORKHORSE else ((26, 27, 27), 0, .45)
    col[defl] = srgb2lin(c_); met[defl] = 0; sm[defl] = s_; cls = np.where(defl, L['paint_black'], cls)
    brass = cls == L['brass']
    if brass.any():
        tn = fbm(P[brass], 5, 3, 70) * .7 + fbm(P[brass], 40, 2, 75) * .3
        tarn = np.clip(.42 + tn * .55, 0, 1)
        col[brass] = col[brass] * (1 - tarn[:, None] * .5) + srgb2lin((98, 74, 42)) * tarn[:, None] * .5
        sm[brass] = .5 - tarn * .18
    painted = np.isin(cls, [L[k] for k in ('paint_blue', 'paint_orange', 'paint_yellow', 'paint_black', 'paint_white',
                                           'paint_red', 'cabinet_grey', 'cab_interior')])
    metal_cls = np.isin(cls, [L[k] for k in ('steel_bright', 'steel_dark', 'tyre_steel', 'brass', 'cast_iron')])
    blue_body = cls == L['paint_blue']

    # Cab interior colour scheme is livery independent: neutral cream walls, dark lower work surfaces.
    if cab_sheet:
        interior_paint = np.isin(cls, [L['paint_blue'], L['cab_interior'], L['paint_white']])
        lower = y < 2.05
        cream = srgb2lin((198, 191, 166)); dado = srgb2lin((46, 50, 50))
        col[interior_paint] = np.where(lower[interior_paint, None], dado, cream)
        sm[interior_paint] = np.where(lower[interior_paint], .4, .46)
        floor = (N[:, 1] > .8) & (y < 1.6)
        col[floor & ~metal_cls] = srgb2lin((70, 66, 58)); sm[floor & ~metal_cls] = .3

    # ------------------------------------------------------------- broad paint character
    pv = fbm(P, 0.8, 3, 1) * .035 + fbm(P, 6, 3, 2) * .012
    comp_var = ((d['mid'].astype(np.int64) * 2654435761) % 1000 / 1000.0 - .5).astype(np.float32) * .03
    col *= (1 + (pv + comp_var * painted)[:, None])
    # Sun fade / chalking on upper, sky-facing paint (hard worked).
    if cfg['fade'] > 0:
        up = np.clip(N[:, 1] * .6 + .4, 0, 1) * sstep(1.0, 3.6, y)
        fade = cfg['fade'] * up * (.6 + .4 * fbm(P, 1.4, 3, 3)) * painted
        lum = col.mean(1, keepdims=True)
        chalk = lum * .8 + srgb2lin((120, 125, 132)) * .2 * (1 if pal is BLUE else .6)
        col = col * (1 - fade[:, None] * .45) + chalk * fade[:, None] * .45
        sm -= fade * .25

    # ------------------------------------------------------------- occlusion grime
    ao = np.clip(d['ao'], 0, 1); cav = np.clip(d['cav'], 0, 1)
    occl = np.clip((1 - ao) * .9 + (1 - cav) * .7, 0, 1)
    grime = np.clip(occl * (.55 + .45 * fbm(P, 9, 3, 4)), 0, 1) ** 1.3 * cfg['grime']
    grime_col = srgb2lin((34, 30, 25))
    col = col * (1 - grime[:, None] * .75) + grime_col * grime[:, None] * .75
    sm -= grime * .2

    # ------------------------------------------------------------- dust / road film
    exterior = not cab_sheet
    low = sstep(2.1, 0.35, y) if exterior else sstep(2.0, 1.3, y)
    tops = np.clip((N[:, 1] - .55) / .45, 0, 1)
    dn = fbm(P, 3.2, 4, 5)
    dust = np.clip(low * (.55 + .5 * dn) + tops * (.35 + .4 * fbm(P, 7, 3, 6)) * .8, 0, 1) * cfg['dust']
    dust *= np.where(metal_cls & gis('motion'), .25, 1.0)   # moving parts shed their dust
    dust_col = srgb2lin((126, 112, 92)) if pal is BLUE else srgb2lin((132, 124, 110))
    dm = cfg['dustmix']
    col = col * (1 - dust[:, None] * dm) + dust_col * dust[:, None] * dm
    sm -= dust * .45; met *= 1 - dust * .7
    # General traffic film: a thin, uneven veil of oily soot over everything.
    film = np.clip(cfg['film'] * (.6 + .6 * fbm(P, 1.6, 4, 71)) * (1.15 - .3 * sstep(1.0, 3.8, y)), 0, .6)
    col = col * (1 - film[:, None]) + srgb2lin((46, 42, 36)) * film[:, None]
    sm -= film * .3
    # Fine specks of grit and road dirt: visible only up close.
    spk = np.clip((fbm(P, hf(380), 2, 72) - .42) * 7, 0, 1) * (.25 + .75 * low) * (.3 + .7 * W)
    spk2 = np.clip((fbm(P, hf(520), 2, 73) - .5) * 8, 0, 1) * (.2 + .8 * low) * (.2 + .8 * W)
    col = col * (1 - spk[:, None] * .35) + srgb2lin((30, 27, 22)) * spk[:, None] * .35
    col = col * (1 - spk2[:, None] * .3) + dust_col * 1.3 * spk2[:, None] * .3

    # Brake-block dust: rusty brown on wheels and lower frames.
    if exterior:
        brake = (gis('wheel') | (y < 1.2) & (ax > .6)) * sstep(1.5, .2, y)
        brake = brake * (.5 + .5 * fbm(P, 12, 3, 7)) * cfg['dust']
        brake *= np.where(cls == L['tyre_steel'], .15, 1)
        bcol = srgb2lin((92, 58, 40))
        col = col * (1 - brake[:, None] * .5) + bcol * brake[:, None] * .5
        sm -= brake * .25; met *= 1 - brake * .5

    # ------------------------------------------------------------- rain streaks / runoff
    # Soft, evenly spread runoff: broad faint wash bands plus a few finer runs, fading
    # smoothly with surface slope and height. No clustering masks or segment cuts, which
    # read as patchy, abruptly ending streaks in game.
    vert = sstep(.85, .35, np.abs(N[:, 1]))
    warp = np.stack([fbm(P, 2.5, 2, 60) * .02, np.zeros(n, np.float32), fbm(P, 2.5, 2, 61) * .02], 1)
    Pw = P + warp
    s1 = fbm(Pw, 1.0, 3, 8, stretch=(14, .45, 14))
    s2 = fbm(Pw, 1.0, 3, 9, stretch=(40, 1.0, 40))
    streaks = sstep(-.05, .45, s1) * .65 + sstep(.15, .5, s2) * .35
    top_y = 3.9 if atlas == 'tender' else 3.6
    streaks *= vert * sstep(.4, 1.3, y) * (.45 + .55 * sstep(top_y - 2.2, top_y - .1, y))
    streaks *= cfg['streak'] * (painted | metal_cls) * .6
    scol = srgb2lin((44, 40, 34))
    col = col * (1 - streaks[:, None] * .45) + scol * streaks[:, None] * .45
    sm -= streaks * .1
    # Limescale only where water is handled: around the tender water lids on the top deck.
    lime = np.zeros(n, np.float32)
    if atlas == 'tender' and exterior:
        lid = gis('tender_water_lid')
        if lid.any():
            lp = P[lid]
            for c0 in (lp[lp[:, 2] < np.median(lp[:, 2])].mean(0), lp[lp[:, 2] >= np.median(lp[:, 2])].mean(0)):
                dd = np.linalg.norm((P - c0) * np.array([1, 2.5, 1], np.float32), axis=1)
                lime += np.exp(-(dd / .45) ** 2) * np.clip(fbm(P, 12, 3, 64) * 1.6 + .5, 0, 1)
    lime = np.clip(lime, 0, 1) * cfg['streak'] * .5
    lcol = srgb2lin((176, 174, 164))
    col = col * (1 - lime[:, None] * .35) + lcol * lime[:, None] * .35
    sm -= lime * .2

    # ------------------------------------------------------------- soot
    if exterior:
        if atlas == 'engine':
            chim = np.array([0, 3.85, 5.25], np.float32)
            dch = np.linalg.norm((P - chim) * np.array([1, 1.4, .55], np.float32), axis=1)
            soot = np.exp(-dch / 1.1) * (.4 + .6 * tops) + sstep(3.0, 3.9, y) * .35 * tops
            soot += gis('chimney') * .9 + gis('smoke_deflectors') * sstep(2.6, 3.9, y) * .3
        else:
            soot = sstep(3.2, 4.1, y) * tops * sstep(-1, 4.5, z) * .5
        soot = np.clip(soot * (.6 + .4 * fbm(P, 2.5, 4, 10)), 0, 1) * cfg['soot']
    else:
        soot = sstep(2.6, 3.7, y) * np.clip(1 - np.abs(z + 2.9) / 1.8, 0, 1) * .5 * cfg['soot']
    col = col * (1 - soot[:, None] * .7) + srgb2lin((18, 18, 17)) * soot[:, None] * .7
    sm = sm * (1 - soot * .7) + .1 * soot * .7

    # ------------------------------------------------------------- oil, grease, fuel
    oil = np.zeros(n, np.float32)
    if exterior:
        gear = sstep(1.6, .4, y) * (ax > .55)
        oil += gear * np.clip(fbm(P, 6, 4, 11) * 1.6 + .2, 0, 1) * .6
        oil += gis('motion') * (1 - ao) * 1.2 + gis('motion') * .15
        oil += gis('wheel') * np.exp(-((y - .95) ** 2 + 0) / .03) * .5      # axle-box / hub grease
        if atlas == 'tender':
            fill = gis('tender_oil_filler', 'tender_oil_door')
            if fill.any():
                fp = P[fill]
                for side in (-1, 1):
                    q = fp[np.sign(fp[:, 0]) == side]
                    if not len(q): continue
                    c0 = q.mean(0)
                    dd = np.linalg.norm((P - c0) * np.array([.7, .35, 1], np.float32), axis=1)
                    run = np.exp(-dd / .35) * (y <= c0[1] + .1) * np.clip(s2 * 1.5 + .5, 0, 1)
                    oil += run * 1.2
    else:
        oil += sstep(1.9, 1.4, y) * np.clip(fbm(P, 5, 4, 12) * 1.8 - .1, 0, 1) * .6
        oil += gis('ctl') * (1 - ao) * .6
    oil = np.clip(oil, 0, 1) * cfg['oil']
    ocol = srgb2lin((16, 14, 11))
    col = col * (1 - oil[:, None] * .65) + ocol * oil[:, None] * .65
    sm = np.maximum(sm, sm * (1 - oil) + .72 * oil)          # wet oil stays glossy
    met *= 1 - oil * .5

    # Dried water spots: small pale rings on vertical paint, mostly lower half.
    cell = max(0.012, 6 * ts_med)
    q = P / cell
    jit = np.stack([fbm(P, 90, 1, 80), fbm(P, 90, 1, 81), fbm(P, 90, 1, 82)], 1) * .35
    fr = q + jit - np.floor(q + jit) - .5
    rr = np.sqrt((fr ** 2).sum(1))
    pick = np.clip((fbm(P, 45, 2, 83) - .2) * 4, 0, 1)
    ring = np.clip(1 - np.abs(rr - .28) / .06, 0, 1) * pick * vert * painted * (.35 + .65 * low) * (.3 + .7 * W)
    col = col * (1 - ring[:, None] * .22) + srgb2lin((170, 168, 158)) * ring[:, None] * .22
    sm -= ring * .12
    # Paint blisters / rust pimples on hard-worked paint.
    blis = np.zeros(n, np.float32)
    if cfg['rust'] > 0:
        blis = np.clip((fbm(P, hf(140), 2, 84) - .57) * 9, 0, 1) * np.clip(fbm(P, 3, 2, 85) * 2 + low, 0, 1) * painted * cfg['rust']
        col = col * (1 - blis[:, None] * .5) + srgb2lin((112, 60, 30)) * blis[:, None] * .5
        sm -= blis * .25
    # ------------------------------------------------------------- edge wear, chips, rust
    edge = np.clip(d['edge'], 0, 1)
    col *= 1 + (edge * painted * (.07 + .05 * (1 - W)))[:, None]          # rubbed / wiped edges catch light
    chipn = fbm(P, 22, 4, 13)
    chipn2 = fbm(P, hf(70), 3, 14)
    contact = np.zeros(n, np.float32)
    if exterior:
        steps = (y < 1.7) & (N[:, 1] > .7)
        contact += steps * .6
        contact += gis('cab_door', 'cab_rear_door', 'roof_hatch', 'tender_water_lid', 'tender_oil_door', 'tender_battery_door') * edge * 1.5
    else:
        contact += (N[:, 1] > .8) * (y < 1.6) * np.exp(-((z + 3.4) / 1.0) ** 2) * np.exp(-(x / .8) ** 2) * .9   # crew walkway
        contact += gis('ctl') * edge * 2 + gis('cab_door', 'cab_rear_door') * edge * 1.5
    chip_field = np.clip(edge * 1.6 + contact * .8 + low * .25 * cfg['chips'], 0, 1.5)
    chips = (chipn * .55 + chipn2 * .45 + chip_field * .8 - (1.08 - .55 * cfg['chips'])) * 6
    chips = np.clip(chips, 0, 1) * painted * (cfg['chips'] > 0) * np.where(gis('wheel'), .25, 1.0)
    primer = srgb2lin((112, 52, 36)); bare = srgb2lin((120, 120, 116))
    deep = np.clip((chipn2 + .2) * 2, 0, 1) * contact.clip(0, 1)
    chip_col = primer * (1 - deep[:, None]) + bare * deep[:, None]
    col = col * (1 - chips[:, None]) + chip_col * chips[:, None]
    met = met * (1 - chips) + .7 * deep * chips; sm = sm * (1 - chips) + (.35 + .2 * deep) * chips
    # Rust: bloom around chips, low edges and water paths; drips downwards.
    rust = np.zeros(n, np.float32)
    if cfg['rust'] > 0:
        rn = fbm(P, 14, 4, 15)
        rust = np.clip(chips * .9 + edge * low * (rn + .2) * 1.2 + lime * .3 + streaks * .25 * (rn > .1), 0, 1)
        drip = np.clip(fbm(P, 1.0, 3, 16, stretch=(60, 1.5, 60)) * 2 - .35, 0, 1) * vert * low * (rn + .3).clip(0, 1)
        rust = np.clip(rust + drip * .25, 0, 1) * cfg['rust'] * (painted | (cls == L['cast_iron']) | (cls == L['steel_dark'])) * np.where(gis('wheel', 'motion'), .3, 1.0)
        rcol = srgb2lin((104, 52, 24)) * (1 - (rn[:, None] + 1) * .2) + srgb2lin((140, 82, 40)) * ((rn[:, None] + 1) * .2)
        col = col * (1 - rust[:, None] * .8) + rcol * rust[:, None] * .8
        sm -= rust * .35; met *= 1 - rust
    # Hand polish on contact metal (steps, handles, levers, door edges).
    polish = np.clip(contact * (edge + .3), 0, 1) * metal_cls * cfg['wear']
    sm += polish * .25; col *= 1 + polish[:, None] * .15

    # ------------------------------------------------------------- running metal
    if exterior:
        tread = cls == L['tyre_steel']
        bright_tread = tread & (ax > .55) & (np.abs(N[:, 0]) < .5)    # rolling surface stays polished
        col[bright_tread] = srgb2lin((182, 180, 174)) * (1 + fbm(P[bright_tread], 40, 2, 17)[:, None] * .05)
        sm[bright_tread] = .72; met[bright_tread] = 1
        rods = gis('motion') & metal_cls
        sm[rods] = np.maximum(sm[rods], .55 * cfg['gloss'] + .2)

    # Preserve dial artwork from layout 1 (resampled, never repainted).
    dial = cls == L['dial_face']
    if dial.any():
        old = np.asarray(Image.open(ROOT / f'reference/uv2_before_0212/textures/5AT_{atlas}_albedo.png').convert('RGB')).astype(np.float32) / 255
        u = d['olduv'][dial]; xx = u[:, 0] * SIZE - .5; yy = (1 - u[:, 1]) * SIZE - .5
        x0 = np.clip(np.floor(xx).astype(int), 0, SIZE - 2); y0 = np.clip(np.floor(yy).astype(int), 0, SIZE - 2)
        fx = (xx - x0)[:, None]; fy = (yy - y0)[:, None]
        s = old[y0, x0] * (1 - fx) * (1 - fy) + old[y0, x0 + 1] * fx * (1 - fy) + old[y0 + 1, x0] * (1 - fx) * fy + old[y0 + 1, x0 + 1] * fx * fy
        col[dial] = srgb2lin(s * 255); met[dial] = 0; sm[dial] = .45

    # Tread plate: cab floor and external step treads.
    tread_h = np.zeros(n, np.float32)
    if cab_sheet:
        treadm = (N[:, 1] > .85) & (y < 1.6) & ~dial
    else:
        treadm = (N[:, 1] > .85) & (y < 1.05) & (ax > 1.0) & painted
    if treadm.any():
        q = P[treadm]
        th = chequer(q[:, 0], q[:, 2])
        walk = np.clip(contact[treadm] + .25, 0, 1)
        plate = srgb2lin((70, 70, 67)) * (1 + fbm(q, 8, 3, 50)[:, None] * .08)
        worn = srgb2lin((128, 127, 122))
        tops = th[:, None] * walk[:, None]
        pc = plate * (1 - tops) + worn * tops
        dirt_g = np.clip((1 - th) * (.6 + .4 * fbm(q, 20, 3, 51)), 0, 1) * (.5 + .5 * cfg['grime'])
        pc = pc * (1 - dirt_g[:, None] * .5) + srgb2lin((40, 34, 28)) * dirt_g[:, None] * .5
        col[treadm] = pc
        met[treadm] = .75 * (1 - dirt_g * .7)
        sm[treadm] = .35 + th * walk * .3 - dirt_g * .2
        tread_h[treadm] = th * .0012
    # Electrical cabinet: grey hammertone enamel.
    hammer = cls == L['cabinet_grey']
    if hammer.any():
        hm = fbm(P[hammer], hf(160), 3, 52)
        col[hammer] *= (1 + hm[:, None] * .06)
        tread_h[hammer] += hm * .00012
    # Lived-in cab: window tear stains, hand smudges, yellowed roof.
    if cab_sheet:
        wallv = painted & (np.abs(N[:, 1]) < .4)
        hand = gis('cab_door', 'cab_rear_door') & (y > 1.75) & (y < 2.45)
        smud = np.clip(fbm(P, 16, 4, 74) * 2.0 - .45, 0, 1) * hand * np.clip(edge * 3 + .25, 0, 1)
        col = col * (1 - smud[:, None] * .35) + srgb2lin((40, 36, 32)) * smud[:, None] * .35
        sm += smud * .12
        roof = sstep(2.9, 3.5, y) * painted
        col = col * (1 - roof[:, None] * .1) + srgb2lin((150, 128, 88)) * roof[:, None] * .1

    # Boot scuffs on the lower cab walls.
    if cab_sheet:
        boots = (y < 1.75) & (np.abs(N[:, 1]) < .4) & painted
        sc = np.clip(fbm(P, 9, 4, 53) * 1.8 - .35, 0, 1) * sstep(1.75, 1.42, y) * boots * cfg['wear']
        col = col * (1 - sc[:, None] * .5) + srgb2lin((34, 32, 30)) * sc[:, None] * .5
        sm -= sc * .15

    # Small service stencils, placed from the actual part positions.
    marks = []
    def anchor(*gs):
        m_ = gis(*gs)
        return P[m_] if m_.any() else None
    if atlas == 'tender':
        for g, text in (('tender_oil_door', 'FUEL OIL'), ('tender_battery_door', 'BATTERY  110 V')):
            q = anchor(g)
            if q is None: continue
            for sg in (1, -1):
                qq = q[np.sign(q[:, 0]) == sg]
                if not len(qq): continue
                c0 = np.array([qq[:, 0].max() if sg > 0 else qq[:, 0].min(), qq[:, 1].max() + .07, qq[:, 2].mean()], np.float32)
                near = painted & (np.abs(z - c0[2]) < .3) & (np.abs(y - c0[1]) < .06) & (N[:, 0] * sg > .8) & (ax > 1.0)
                if near.any(): c0[0] = x[near].max() if sg > 0 else x[near].min()
                marks.append((text, c0, '+x' if sg > 0 else '-x', .042))
    if atlas == 'engine':
        for sg in (1, -1):
            band = painted & (np.abs(z + 2.35) < .25) & (np.abs(y - 1.62) < .1) & (N[:, 0] * sg > .8)
            if band.any():
                c0 = np.array([np.median(x[band]), 1.62, -2.35], np.float32)
                marks.append(('DVRT  5AT', c0, '+x' if sg > 0 else '-x', .04))
    for text, c0, side, hgt in marks:
        cov = stencil(text, P, N, c0, side, hgt) * painted
        if not cov.any(): continue
        ink = srgb2lin((226, 222, 206)) * (.75 if W > .5 else 1)
        cov *= np.clip(1 - chips - dust * .6 - rust, 0, 1)
        col = col * (1 - cov[:, None] * .92) + ink * cov[:, None] * .92
        print('  stencil', repr(text), side, np.round(c0, 2), int((cov > .5).sum()), 'texels', flush=True)

    # Gloss scale for the finish.
    sm = np.where(painted, sm * (0.75 + .25 * cfg['gloss']), sm)

    # Backhead (engine sheet, faces the crew): one livery-independent finish so the
    # cab reads identically in every skin. Seeds and values never depend on cfg.
    bh = np.zeros(n, bool)
    if atlas == 'engine':
        bh = (z > -3.25) & (z < -2.35) & (N[:, 2] < -.55) & (y > 1.35) & (y < 3.75) & (ax < 1.15)
        if bh.any():
            q = P[bh]; qy = q[:, 1]
            base = srgb2lin((40, 42, 43)) * (1 + (fbm(q, 2, 3, 46) * .1 + fbm(q, 9, 3, 40) * .09 + fbm(q, 60, 3, 41) * .06)[:, None])
            warm = np.clip(fbm(q, 1.5, 3, 47) * .8 + .2, 0, 1)
            base = base * (1 - warm[:, None] * .25) + srgb2lin((54, 46, 40)) * warm[:, None] * .25
            heat = sstep(1.5, 2.4, qy) * (1 - sstep(2.6, 3.6, qy)) * np.exp(-(q[:, 0] / .5) ** 2) * .35
            base = base * (1 - heat[:, None] * .4) + srgb2lin((52, 44, 38)) * heat[:, None] * .4
            sootb = sstep(3.0, 3.7, qy) * (.5 + .5 * fbm(q, 6, 3, 42)) * .6
            base *= 1 - sootb[:, None] * .5
            occ_b = np.clip((1 - ao[bh]) * 1.1 + (1 - cav[bh]) * .9, 0, 1)
            base *= 1 - occ_b[:, None] * .55
            drip = np.clip(fbm(q, 1.0, 3, 43, stretch=(70, 1.4, 70)) * 2.6 - .35, 0, 1) * sstep(3.4, 1.9, qy) * .8
            base = base * (1 - drip[:, None] * .6) + srgb2lin((14, 12, 10)) * drip[:, None] * .6
            rub = np.clip(edge[bh] * 1.4 * (fbm(q, 30, 3, 44) + .4), 0, 1) * (qy < 3.1)
            base = base * (1 - rub[:, None] * .5) + srgb2lin((96, 98, 96)) * rub[:, None] * .5
            wipe = np.clip(fbm(q, 5, 3, 48, stretch=(1, 3, 1)) * 2 - .3, 0, 1) * (qy < 2.6) * .35
            base = base * (1 + wipe[:, None] * .35)
            spec = np.clip((fbm(q, hf(260), 2, 49) - .6) * 9, 0, 1) * .6
            base = base * (1 - spec[:, None] * .6) + srgb2lin((22, 19, 16)) * spec[:, None] * .6
            col[bh] = base
            met[bh] = .25 + rub * .5
            sm[bh] = np.clip(.42 + drip * .3 - sootb * .25 + rub * .2 - occ_b * .1, .08, .8)

    sm += fbm(P, 30, 3, 18) * .04
    sm = np.clip(sm, .04, .9); met = np.clip(met, 0, 1); col = np.clip(col, 0.004, 1)

    # ------------------------------------------------------------- relief (height in metres)
    h = np.zeros(n, np.float32)
    h += fbm(P, 2.2, 3, 19) * .0012 * painted * (.4 + .6 * W) * ~bh       # panel oil-canning
    h += bh * fbm(P, hf(90), 3, 45) * .00008                                # cast backhead grain
    h -= chips * .00006
    h += rust * (fbm(P, hf(180), 3, 20) * .00012 + .00005)
    h += (dust * .00003 + grime * .00002) * fbm(P, hf(120), 2, 21)
    h += oil * .00002
    h += blis * .00025 + ring * .000015
    h += tread_h
    height = np.zeros(SIZE * SIZE, np.float32); height[d['idx']] = h
    height = height.reshape(SIZE, SIZE)
    ts = np.full(SIZE * SIZE, np.median(d['tsize']), np.float32); ts[d['idx']] = d['tsize']; ts = ts.reshape(SIZE, SIZE)
    owner = np.zeros(SIZE * SIZE, np.int32); owner[d['idx']] = d['mid']; owner = owner.reshape(SIZE, SIZE)
    def grad(axis, sign):
        nb = np.roll(height, -sign, axis); same = np.roll(owner, -sign, axis) == owner
        return np.where(same, nb - height, 0)
    dhu = (grad(1, 1) - grad(1, -1)) / (2 * ts)
    dhv = -(grad(0, 1) - grad(0, -1)) / (2 * ts)
    hn = np.stack([-dhu, -dhv, np.ones_like(dhu)], -1)
    hn /= np.linalg.norm(hn, axis=-1, keepdims=True)
    bev = np.zeros((SIZE * SIZE, 3), np.float32); bev[:] = (.5, .5, 1); bev[d['idx']] = d['bevel']
    bn = bev.reshape(SIZE, SIZE, 3) * 2 - 1
    bad = bn[..., 2] < .05; bn[bad] = (0, 0, 1)                           # reversed source faces
    # Whiteout blend of rounded-edge and surface-relief normals.
    nrm = np.stack([bn[..., 0] + hn[..., 0], bn[..., 1] + hn[..., 1], bn[..., 2] * hn[..., 2]], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)

    # ------------------------------------------------------------- write
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    alb = np.zeros((SIZE * SIZE, 4), np.uint8); alb[:, 3] = 255
    alb[d['idx'], :3] = np.round(lin2srgb(col) * 255)
    mm = np.zeros((SIZE * SIZE, 4), np.uint8); mm[:, 1] = 255
    mm[d['idx'], 0] = np.round(lin2srgb(met) * 255); mm[d['idx'], 3] = np.round(sm * 255)
    Image.fromarray(alb.reshape(SIZE, SIZE, 4)).save(out_dir / f'5AT_{atlas}_albedo.png')
    Image.fromarray(mm.reshape(SIZE, SIZE, 4)).save(out_dir / f'5AT_{atlas}_metallic.png')
    nn = np.zeros((SIZE, SIZE, 4), np.uint8); nn[..., 3] = 255
    nn[..., :3] = np.round((nrm * .5 + .5) * 255)
    Image.fromarray(nn).save(out_dir / f'5AT_{atlas}_normal.png')
    print(f'{skin}/{atlas}: {n} texels in {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    skin = sys.argv[1]
    atlases = sys.argv[2].split(',') if len(sys.argv) > 2 else (['cab'] if skin == 'SharedCab' else ['engine', 'tender'])
    out = sys.argv[3] if len(sys.argv) > 3 else str(ROOT / 'textures/uv_layout2/skins' / skin)
    for a in atlases: author(skin, a, out)
