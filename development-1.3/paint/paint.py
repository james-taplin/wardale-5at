"""Paints one sheet in one finish. Colour zones come from the release 1.2 blue livery, so every skin keeps its layout; dirt, rust, streaks and wear are placed on the loco in space.
python paint.py engine|tender|cab DVRT|Relic|Relic_Rusty|Null FLAT_FOLDER OUT_FOLDER
Relic is the clean blue ("Demo. New" in the game), Relic_Rusty the same blue left out to rot ("Demo. Old"). DVRT_New is a finished skin: see adopt.py."""
import sys, os, math, numpy as np; from PIL import Image
SHEET, FINISH, FLAT, OUT = sys.argv[1:5]; H = os.path.dirname(os.path.abspath(__file__)); N = 2048; d = np.load(f'{FLAT}/{SHEET}.npz'); on = d['part'] >= 0; names = [str(n) for n in d['names']]
pic = lambda p: np.asarray(Image.open(p).convert('RGBA').resize((N, N)), np.float32) / 255
if SHEET == 'cab': old, om, normal = pic(H + '/zones/old_cab_albedo.png'), pic(H + '/zones/old_cab_metallic.png'), None; nul = old
else: R = f'{H}/zones/'; old, om, nul = (pic(f'{R}{q}_{SHEET}_{k}.png') for q, k in (('New', 'albedo'), ('New', 'metallic'), ('Null', 'albedo')))
c = lambda *a: np.array(a, np.float32) / 255
if SHEET == 'tender':
    from places import cubby; old, nul, roof = old.copy(), nul.copy(), cubby(d); body = np.abs(old[..., :3] - c(12, 40, 90)).max(2) < .05; old[roof, :3] = c(12, 40, 90); nul[roof, :3] = np.median(nul[body][:, :3], 0)                 # the roof panel round the tender's cubby is body blue, not the cubby's own pale colour
# ---- everything below works on the pixels in use, one long list
P = d['pos'][on]; Nn = d['nrm'][on].astype(np.float32); part = d['part'][on]; hf = np.repeat(np.repeat(d['half'].astype(np.float32), 2, 0), 2, 1)
k = np.ones(3) / 3; blur = lambda a: sum(np.roll(a, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1)) / 9
A = blur(hf[..., 0])[on]; E = blur(hf[..., 1])[on]; U = hf[..., 2][on]; O = old[on][:, :3]; X, Y, Z = P.T; aX = abs(X); ny = Nn[:, 1]; up = np.clip(ny, 0, 1); side = 1 - abs(ny); is_ = lambda *w: np.isin(part, [i for i, n in enumerate(names) if any(q in n for q in w)])
def kept(make):
    """The grain in space is the same for every finish and every try: work it out once and keep it beside the flat sheet."""
    def get(f, seed, *n):
        path = f'{FLAT}/grain/{SHEET}_{seed}_{"_".join("%g" % x for x in np.atleast_1d(f))}{"_%d" % n[0] if n else ""}_{make.__name__}.npy'
        if os.path.exists(path) and os.path.getmtime(path) > os.path.getmtime(f'{FLAT}/{SHEET}.npz'): return np.load(path).astype(np.float32)
        r = make(f, seed, *n); os.makedirs(FLAT + '/grain', exist_ok=True); tmp = f'{path}.{os.getpid()}.npy'; np.save(tmp, r.astype(np.float16))
        try: os.replace(tmp, path)
        except PermissionError: os.remove(tmp)                                   # another sheet's job is reading it already
        return r
    return get
def noise(f, seed):
    q = P * np.asarray(f, np.float32) + np.random.default_rng(seed).random(3).astype(np.float32) * 97; i = np.floor(q).astype(np.int32); w = q - i; w = w * w * (3 - 2 * w); r = 0; tab = np.random.default_rng(seed + 1).random(65536).astype(np.float32)
    for a in (0, 1):
        for b in (0, 1):
            for e in (0, 1): h = ((i[:, 0] + a) * 73856093 ^ (i[:, 1] + b) * 19349663 ^ (i[:, 2] + e) * 83492791) & 65535; r = r + tab[h] * (w[:, 0] if a else 1 - w[:, 0]) * (w[:, 1] if b else 1 - w[:, 1]) * (w[:, 2] if e else 1 - w[:, 2])
    return r
plain = noise; noise = kept(noise)
@kept
def fbm(f, seed, n=4): f = np.asarray(f, np.float32); return sum(plain(f * 2.03 ** i, seed * 100 + i * 7) * .5 ** i for i in range(n)) / sum(.5 ** i for i in range(n))
def box(a, r):
    """Mean over a square of 2r+1 pixels."""
    q = np.pad(a.astype(np.float32), ((r + 1, r), (r + 1, r)), 'edge').cumsum(0).cumsum(1); k = 2 * r + 1; return (q[k:, k:] - q[:-k, k:] - q[k:, :-k] + q[:-k, :-k]) / k ** 2
def even(w, r=.011, cell=.004):
    """Evens out the edge of a painted line in space, so that it no longer follows the pixels of the old sheet: the line's share within r metres, per side of the loco."""
    out = np.array(w, np.float32); near_ = box((lambda a: (a.__setitem__(on, w), a)[1])(np.zeros((N, N), np.float32)), 4)[on] > .001
    for sg in (-1, 1):
        q = near_ & (X * sg > 0) & (abs(Nn[:, 0]) > .30)
        if not q.any(): continue
        gy, gz = (Y[q] - Y[q].min()) / cell + 12, (Z[q] - Z[q].min()) / cell + 12; iy, iz = gy.astype(int), gz.astype(int); shape = (iy.max() + 14, iz.max() + 14); a = np.bincount(iy * shape[1] + iz, w[q], shape[0] * shape[1]).reshape(shape); b = np.bincount(iy * shape[1] + iz, minlength=shape[0] * shape[1]).reshape(shape).astype(np.float32); k = max(1, int(round(r / cell / 1.4)))
        for _ in range(3): a, b = box(a, k), box(b, k)
        f = a / np.maximum(b, 1e-4); y0, z0 = np.floor(gy - .5).astype(int), np.floor(gz - .5).astype(int); u, v = gy - .5 - y0, gz - .5 - z0; out[q] = f[y0, z0] * (1 - u) * (1 - v) + f[y0 + 1, z0] * u * (1 - v) + f[y0, z0 + 1] * (1 - u) * v + f[y0 + 1, z0 + 1] * u * v
    return out
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); M = lambda a, b, t: a + (b - a) * t[:, None]
near = lambda col, r=.16: np.exp(-(((O - c(*col)) ** 2).sum(1) / r ** 2)); wide, mid, fine = fbm(1.1, 1), fbm(5, 2), fbm(28, 3, 3)
rgb = np.zeros((len(P), 3), np.float32) + .1; sm = np.full(len(P), .4, np.float32); me = np.zeros(len(P), np.float32); height = np.zeros(len(P), np.float32)
def coat(col, w, s=None, m=None):
    global rgb, sm, me
    w = np.clip(w, 0, 1).astype(np.float32); rgb = M(rgb, col if getattr(col, 'ndim', 1) == 2 else c(*col), w); sm = sm if s is None else sm + (s - sm) * w; me = me if m is None else me + (m - me) * w
def zones(table):
    """table: old colour -> new colour, smoothness, metal"""
    global rgb, sm, me
    w = np.stack([near(a, .20) + 1e-9 for a, *_ in table], 1) ** 3; w /= w.sum(1, keepdims=True); rgb = w @ np.stack([c(*b) for _, b, *_ in table]); sm = w @ np.array([t[2] for t in table], np.float32); me = w @ np.array([t[3] for t in table], np.float32); return {t[4]: w[:, i] for i, t in enumerate(table) if len(t) > 4}

if SHEET != 'cab':
    BLUE, STEEL, DARK, GREY, ORANGE = (12, 40, 90), (138, 150, 156), (26, 28, 28), (52, 64, 62), (212, 148, 14); new = FINISH in ('Relic', 'Relic_Rusty'); ruin = FINISH == 'Relic_Rusty'; worn = FINISH == 'DVRT'
    if new: table = [(BLUE, (12, 40, 100), .86, 0, 'body'), (ORANGE, (222, 128, 14), .86, 0, 'line'), (DARK, (27, 28, 30), .60, 0, 'dark'), (GREY, (43, 46, 49), .55, 0, 'grey'), (STEEL, (170, 172, 173), .80, 1, 'steel'), ((0, 0, 0), (12, 12, 13), .35, 0, 'black'), ((160, 165, 160), (196, 192, 180), .6, 0, 'pale')]
    else: table = [(BLUE, (31, 32, 33), .34, 0, 'body'), (ORANGE, (84, 27, 24), .28, 0, 'line'), (DARK, (27, 28, 28), .28, 0, 'dark'), (GREY, (34, 35, 35), .25, 0, 'grey'), (STEEL, (146, 146, 143), .58, .78, 'steel'), ((0, 0, 0), (11, 11, 12), .3, 0, 'black'), ((160, 165, 160), (104, 103, 100), .44, .5, 'pale')]
    z = zones(table)
    body, line, dark, grey, steel = (z[q] for q in ('body', 'line', 'dark', 'grey', 'steel')); painted = np.clip(body + line + dark + grey, 0, 1)
    if new: coat((217, 158, 24), line * S(.625, .675, O[:, 1] / np.maximum(O[:, 0], .05)))      # door, front and rear panels golden yellow as in 1.2; only the lining is orange
    # wheels: darker centres, a pale rim, a bright tread
    W = is_('wheelset'); axle = {'wheelset_driving': (0, .94), 'wheelset_leading': (2.134, .94), 'wheelset_trailing': (-2.578, .94), 'bogie_wheelset_1': (5.715, .47), 'bogie_wheelset_2': (3.81, .47), 'tender_wheelset_1': (-6.144, .53), 'tender_wheelset_2': (-8.0, .53), 'tender_wheelset_3': (-11.55, .53), 'tender_wheelset_4': (-13.45, .53)}; r = np.zeros(len(P), np.float32); R = np.ones(len(P), np.float32); w0 = np.zeros(len(P), np.float32); start = np.full(len(P), .907, np.float32)
    for n, (az, ar) in axle.items():
        q = is_('/' + n) | np.isin(part, [i for i, x in enumerate(names) if x.split('/')[-1] == n])
        if q.any(): az = (Z[q].min() + Z[q].max()) / 2; ay = (Y[q].min() + Y[q].max()) / 2; r[q] = np.hypot(Y[q] - ay, Z[q] - az); ar = r[q & (aX < .80)].max() if (q & (aX < .80)).any() else ar; R[q] = ar; w0[q] = 1; start[q] = .907 if n.startswith('wheel') else .845
    face = w0 * S(.35, .7, abs(Nn[:, 0])) * (X * Nn[:, 0] > 0); band = r / R; rim = face * S(-.004, .004, band - start) * (aX > .70); tyre = w0 * np.maximum(S(.955, .965, band) * (1 - rim), (1 - face) * S(.93, .94, band)); axle_end = is_('wheelset_driving', 'wheelset_leading', 'wheelset_trailing') * face * (r < .150); hub = w0 * (1 - rim) * (1 - tyre) * painted
    # the balance weight is a raised plate of its own; every finish sets it off with a dark line round it
    weight = is_('wheelset_driving', 'wheelset_leading', 'wheelset_trailing') * (aX > .7965) * (aX < .806) * (r > .30) * (r < .872) * face; gap = np.zeros(len(P), np.float32)
    for n in ('wheelset_driving', 'wheelset_leading', 'wheelset_trailing'):
        q = is_(n) & (face > .5)
        for sg in (-1, 1):
            w = q & (X * sg > 0)
            if not w.any(): continue
            gy, gz = np.rint((Y[w] - Y[w].min()) * 100).astype(int), np.rint((Z[w] - Z[w].min()) * 100).astype(int); g = np.zeros((gy.max() + 1, gz.max() + 1), np.float32); np.maximum.at(g, (gy, gz), (weight[w] > .5) * 1.); g = (box(g, 1) > .5) * 1.; gap[w] = S(.05, .45, box(g, 1))[gy, gz] * (weight[w] < .5)
    if new: coat((9, 23, 58), hub, .80, 0); coat((14, 46, 116), hub * weight, .84, 0); coat((4, 8, 20), hub * gap * (aX > .755) * (r < .89) * .9, .5, 0); coat((44, 45, 47), axle_end, .55, .3); coat((214, 208, 192), rim, .66, 0); coat((150, 151, 152), tyre, .82, 1)
    smoke = is_('chimney') | (is_('boiler') & (Z > 3.75)) 
    if new:
        coat((24, 25, 27), smoke * body, .66, 0); tone = .94 + .12 * wide; rgb *= tone[:, None]; sm *= .95 + .07 * mid; sm -= .10 * (1 - A) * painted; height = .03 * noise(60, 9) * painted
        coat((60, 52, 42), .22 * S(1.5, .4, Y) * mid * (1 - steel) + .16 * (1 - A) * S(.35, .7, mid), .45); coat((34, 30, 26), .35 * (1 - A) * steel, .5)
    if worn:
        # After the game's own steam locos, as measured on their sheets: nearly black and nearly without colour (middle brightness .12), fine upright scratches, soft grey dust on whatever faces up,
        # darker round every fitting, rust only in corners and underneath, and pipes, rails and bands in the same black as the boiler.
        BLACK = (31, 32, 33); LINE = tuple(map(int, os.environ.get('W13_LINE', '101,96,85').split(','))); gear = is_('wheelset', 'rod', 'link', 'lever', 'crosshead', 'spindle', 'arm') | (is_('chassis') & (Y < 1.75)); lay = np.zeros((N, N), np.float32); lay[on] = line; k = 7 if SHEET == 'engine' else 13
        patch = box(box((lay > .5) * 1., k) > .80, k + 1)[on] > 0; e = 1 if SHEET == 'engine' else 3; thin = S(.34, .66, even(S(.35, .65, line) * ~patch * ~is_('boiler', 'front_shell', 'deflector', 'chassis'))) * S(.30, .55, abs(Nn[:, 0])); coat(BLACK, np.clip(line * 1.5, 0, 1), .33, 0); coat(LINE, thin, .28, 0); painted = np.clip(painted + thin, 0, 1)                                                       # the livery's large orange areas are black here; only its thin line stays, in a dull dark red
        metal = np.clip(steel + z['pale'], 0, 1) * gear; strip = np.clip(steel + z['pale'], 0, 1) * ~gear; coat((34, 35, 35), strip, .34, 0); strip = strip * ~is_('cab_', 'tender_body'); coat((100, 99, 96), strip, .50, .66); painted = np.clip(painted - strip, 0, 1); worked = painted                 # boiler bands and handrails: dull steel, as in 1.2                 # the old bright strips are shared by dozens of small parts: one part's scratch must not show on another, so they stay plain
        free = S(.16, .78, A); cloud = fbm(2.1, 31, 5); rgb *= (1 + .26 * (fbm(.9, 11, 4) - .5) + .20 * (cloud - .5) + .16 * (fine - .5))[:, None]
        calm = 1 - is_('boiler') * S(.090, .060, abs(Y - 2.405)) * S(1.2, 1.4, Z) * S(3.80, 3.65, Z) * (aX > .6)      # the thin oil pipes wear the paint of the boiler behind them: an upright streak there is a pale dash on each pipe
        scratch = S(.62, .92, noise((47, 1.1, 47), 21)); runs = S(.64, .90, noise((43, .9, 43), 22)) * S(.36, .66, noise((6, 1.6, 6), 24)); some = S(.40, .68, fbm((1.4, .9, 1.4), 25)); coat((72, 72, 69), worked * side * scratch * some * free * calm * .27, .30); coat((13, 13, 14), worked * side * runs * calm * (1 - .6 * some) * .44, .38)      # thin and broken up: wide ones that all start at one height look like a curtain
        soot = np.exp(-((Z - 4.6) / 3.0) ** 2) * S(2.85, 3.5, Y) * (up > .05) if SHEET == 'engine' else 0 * Y
        flow = noise((1.2, 1.0, 21), 33) * .6 + noise((2.5, 2.1, 47), 34) * .4; lie = S(.14, .84, ny + .42 * (flow - .5)); coat((98, 96, 89), worked * lie * (.25 + .75 * free) * (.62 + .8 * (cloud - .5) + .35 * (fine - .5)) * .54 * (1 - .75 * smoke) * (1 - .62 * soot), .11)                    # dust, washed down over the shoulders
        front = is_('cab_shell') & (Z > -2.62) & (Nn[:, 2] > .45) & (aX > .85); coat(BLACK, front * worked * (.72 - .40 * S(2.75, 2.35, Y)) * (.85 + .5 * (mid - .5)), .30)
        coat((20, 19, 18), (worked + .6 * metal) * (1 - free) * .60, .15); low = S(1.45, .30, Y); coat((66, 63, 57), (worked + .3 * metal) * low * (.14 + .50 * mid) * (.4 + .6 * free), .10)
        coat((22, 21, 21), worked * soot * (.45 + .6 * cloud), .07)
        hidden = np.clip(S(.62, .16, A) + .8 * S(-.30, -.8, ny), 0, 1); rust = M(np.tile(c(37, 33, 29), (len(P), 1)), c(58, 47, 39), S(.40, .75, fine)); rusty = hidden * S(.52, .74, fbm(9, 41, 5)) * .34 + S(.73, .83, fbm(15, 43, 4)) * S(.5, .7, mid) * .10 * (1 - .8 * smoke); coat(rust, worked * rusty * (1 - .45 * smoke), .05)
        under = np.exp(-U / .22) * side * (U < 8); coat((46, 42, 38), worked * under * S(.60, .82, noise((31, 1.2, 31), 51)) * .30, .10)
        lime = S(.52, .84, noise((19, .8, 19), 61)) * side * (is_('boiler') & (Z < -.2) & (Y < 2.95) & (Y > 1.7)); coat((104, 102, 95), lime * .13 * S(.35, .70, mid), .10)
        edge = blur(hf[..., 1]); chip = S(.16, .46, (edge - .85 * box(edge, 11))[on]) * (1 - S(.30, .52, box(edge, 4)[on])) * S(.42, .60, .5 * fine + .5 * mid) * ~(is_('cab_shell', 'fairing') & (abs(Z + 2.70) < .08) & (abs(Nn[:, 0]) > .9) & (Y < 2.1)); coat((92, 91, 87), worked * chip * .34, .34, .1);      # no chips where cab side and fairing meet flush coat(BLACK, thin * S(.57, .72, .5 * fine + .5 * mid) * .70)
        # wheels as in 1.2: black discs, the balance weight standing out in dark grey with a dark line round it, steel tyres with dirt in the grain, grease round the axle
        coat((30, 31, 32), hub, .30, 0)
        coat((66, 66, 65), hub * weight * (.88 + .4 * (cloud - .5)), .36); coat((10, 10, 10), hub * gap * (aX > .755) * (r < .89) * .85, .2); coat((60, 57, 51), hub * S(.40, .74, fbm(5, 71, 4)) * .24, .10); coat((92, 91, 88), hub * chip * .5, .36)
        coat((122, 121, 118), rim, .40, .45); coat((48, 47, 45), rim * S(.47, .62, fbm(13, 73, 4)) * .55, .18, .15); coat((120, 119, 116), tyre, .58, .75); oil = np.exp(-(r / .17) ** 2) * w0; coat((18, 17, 16), np.clip(oil, 0, 1) * S(.40, .62, mid) * .60, .62)
        # rods and motion: oily steel, black grease where it gathers, a little dried brown in the corners
        rod = metal * (1 - w0); coat((26, 25, 23), rod * S(.54, .76, noise((11, 11, 3), 71)) * .42, .60, .25); coat((24, 23, 21), rod * (1 - free) * .62, .42, .1); coat((52, 47, 41), rod * (1 - free) * S(.5, .72, mid) * .30, .15, .1); coat((150, 150, 147), rod * chip * .55, .60, .8)
        L = rgb @ np.array([.2126, .7152, .0722], np.float32); q = (painted > .5) & (w0 < .5); was = np.percentile(L[q], (5, 25, 50, 75, 95)); want = np.interp(L, np.r_[0, was, 1], (0, .056, .092, .124, .196, .300, 1)); rgb *= (1 + (want / np.maximum(L, 1e-4) - 1) * np.clip(painted * (1 - w0) * (1 - thin), 0, 1))[:, None]          # deeper blacks beside the dust, as on the game's own locos
        sm = np.clip(sm * (.78 + .44 * fine), .02, .7); height = .05 * noise(45, 9) * painted + .10 * rusty * fine * painted - .16 * chip * painted
    if FINISH == 'Null':
        Q = nul[on][:, :3]; bare = np.exp(-((Q - c(30, 36, 36)) ** 2).sum(1) / .16 ** 2); prime = np.clip(1 - steel * (1 - rim), 0, 1) * (1 - bare); rgb[:] = c(34, 35, 36); sm[:] = .3; me[:] = 0; coat((138, 134, 130), steel, .48, 1); tone = 137 + 14 * (wide - .5) + 8 * (fine - .5); coat(np.stack([tone, tone * 1.0, tone * 1.03], 1).astype(np.float32) / 255, prime, .33, 0)
        fill = fbm(3.1, 81, 5); spot = S(.632, .660, fill); coat((157, 151, 143), prime * spot * .85, .16, 0); coat((146, 143, 140), prime * S(.590, .640, fill) * (1 - spot) * .6, .22); weld = S(.35, .6, E) * S(.5, .62, mid); coat((150, 148, 146), prime * weld * .55, .5, .8); brush = noise((3, 60, 60), 83); sm += .05 * (brush - .5) * prime; coat((96, 92, 88), prime * .30 * (1 - A), .2); coat((140, 138, 135), tyre, .7, 1); coat((116, 115, 116), hub * weight * .75, .36, 0); coat((62, 61, 61), hub * gap * (aX > .755) * (r < .89) * .85, .3, 0); coat((66, 66, 67), axle_end, .45, .3); height = .16 * spot * prime + .05 * fine
    if SHEET == 'engine':                                                                # edges of the exterior sheet that show inside the cab take the cab's colours
        inside = is_('cab_shell') & (Z > -4.96) & (Z < -1.9) & (aX < 1.262) & (Y > 1.39) & (Y < 3.55); low = inside & (Y < 2.40) & (aX < 1.12); coat((44, 74, 62) if new else (52, 67, 56) if worn else (137, 137, 141), low * 1., .7 if new else .33, 0)
        reveal = is_('cab_shell') & (aX > 1.20) & (aX < 1.305) & (abs(Nn[:, 0]) < .3) & (Y > 2.35) & (Y < 3.3) & (Z < -2.6); coat((26, 27, 29) if new else (33, 32, 31), reveal * 1., .5 if new else .3, 0)
    if ruin:
        # After the game's own S282 in this paint: mostly dry brown rust and grey grime, with ragged islands of faded paint, pale undercoat showing round each flake, orange speckle, rust running down the sides and soot on top.
        gear = is_('wheelset', 'rod', 'link', 'lever', 'crosshead', 'spindle', 'arm') | (is_('chassis') & (Y < 1.75)); bright = np.clip(steel + z['pale'], 0, 1) * (1 - w0); recess = is_('tender_body') & (aX < .48) & (Z > -6.5) & (Z < -5.4) & (abs(Nn).max(1) > .97); strip = bright * ~gear * ~recess; painted = np.clip(np.clip(painted, 0, 1) * (1 - bright) + bright * recess, 0, 1); free = S(.16, .78, A); big, cloud, drip = fbm(.62, 91, 3), fbm(2.3, 92, 5), fbm((9, 1.15, 9), 93, 4); speck = fbm(17, 94, 3); streak = noise((31, 1.0, 31), 100); fall = side * (1 - w0); drip = drip * (1 - w0) + fbm(8, 103, 4) * w0      # nothing runs down a wheel: it turns
        calm = 1 - is_('boiler') * S(.090, .060, abs(Y - 2.405)) * S(1.2, 1.4, Z) * S(3.80, 3.65, Z) * (aX > .6)
        soot = np.exp(-((Z - 4.6) / 3.0) ** 2) * S(2.7, 3.5, Y) * (up > .05) if SHEET == 'engine' else 0 * Y; heat = S(3.6, 4.2, Z) * is_('boiler', 'chimney') + .5 * S(5.6, 6.2, Z) * is_('front_shell') if SHEET == 'engine' else 0 * Y
        def rot(seed): return M(M(np.tile(c(54, 39, 31), (len(P), 1)), c(103, 70, 51), S(.34, .64, cloud)), c(152, 86, 40), np.clip(S(.56, .72, speck) * .8 + S(.62, .86, streak) * fall * .7, 0, 1) * (.2 + .8 * S(.42, .60, fbm(1.7, seed, 3))) * .8)
        F = .5 + .85 * (big - .5) + .75 * (cloud - .5) + (.5 + .85 * fall) * (drip - .5) + .55 * (fine - .5) - .07 * up - .30 * heat - .10 * S(1.3, .4, Y) - .10 * S(.30, .60, E) - .10 * (1 - free) - .05 * w0 + .05 * weight; T = float(os.environ.get('W13_T', '.53'))
        left = S(T - .012, T + .012, F) * painted; under = S(T - .050, T - .026, F) * (1 - left) * painted * S(.38, .60, noise(7, 101)); print('W13 paint left on', SHEET, '%.0f%%' % (100 * (left * body).sum() / body.sum()))
        chalk = M(M(np.tile(c(60, 60, 57), (len(P), 1)), c(92, 112, 140), np.clip(body + hub, 0, 1)), c(134, 116, 84), line); chalk = M(chalk, c(122, 118, 104), bright * recess); rgb = M(rgb, c(150, 146, 130), bright * recess); paint = M(rgb, chalk, np.clip(.50 + .9 * (cloud - .5) + 1.1 * (drip - .5) + .15 * up, .2, .9)); bare = rot(95)
        grey_ = S(.46, .62, fbm(1.3, 96, 4)) * (.35 + .5 * free); bare = M(bare, c(76, 75, 69), grey_ * .62); coat(bare, painted, .10, 0); coat((132, 128, 124), under * (.45 + .5 * mid), .16, 0); coat(paint, left, .30, 0)
        runs = S(.60, .84, noise((37, 1.1, 37), 97)) * S(.36, .62, noise((5, 1.5, 5), 98)) * fall * calm; coat((74, 50, 36), painted * runs * .62, .09); coat((26, 24, 23), painted * S(.62, .88, noise((29, .8, 29), 99)) * fall * calm * .42, .12)
        flow = noise((1.2, 1.0, 21), 33) * .6 + noise((2.5, 2.1, 47), 34) * .4; coat((92, 89, 81), painted * S(.14, .84, ny + .42 * (flow - .5)) * (.3 + .7 * free) * (.55 + .8 * (cloud - .5)) * .50 * (1 - .8 * soot), .07); coat((21, 20, 20), painted * np.clip(soot * (.55 + .7 * (cloud - .5)) + .45 * heat * mid, 0, 1), .06); coat((68, 62, 53), painted * S(1.5, .3, Y) * (.15 + .55 * mid), .07)
        rgb *= (1 - painted * (.42 * S(.46, .66, fbm(.8, 102, 4)) + .22 * S(2.2, 1.1, Y)))[:, None]; coat((19, 17, 15), painted * (1 - free) * .66, .08)                    # old oil and coal-black grime in broad clouds, heavier towards the bottom
        # bands and handrails share their strip of the sheet between many parts: one plain dull rusty steel. Rods and motion: brown skin with greased, still moving places. Wheels: grey-brown, a little white left on the rims, tread worn bright.
        coat((84, 71, 60), strip, .22, .25); rod = bright * gear; coat((86, 76, 67), rod, .34, .45); coat(rot(95), rod * S(.44, .62, cloud) * .75, .14, .1); coat((26, 24, 21), rod * np.clip(S(.52, .74, noise((11, 11, 3), 71)) * .45 + (1 - free) * .6, 0, 1), .42, .1)
        coat((98, 86, 76), np.clip(steel + z['pale'], 0, 1) * w0, .32, .45); coat((92, 82, 72), rim, .14, .1); coat((166, 160, 148), rim * S(.55, .63, fbm(11, 73, 4)) * .55, .22, 0); coat((104, 99, 94), tyre, .48, .7); coat((8, 9, 10), hub * gap * (aX > .755) * (r < .89) * .75, .15); oil = np.exp(-(r / .17) ** 2) * w0; coat((22, 20, 18), np.clip(oil, 0, 1) * S(.36, .6, mid) * .7, .5)
        sm = np.clip(sm * (.75 + .5 * fine), .02, .6); height = (.34 * left + .12 * under + .16 * fine * (1 - left)) * painted
    keep = z['black'] * (1 - painted); coat((12, 12, 13), keep, .35, 0)
else:
    WALL, GREEN, BLACK, BRASS, STEEL, RED = (118, 128, 118), (62, 80, 76), (32, 34, 33), (150, 112, 48), (132, 146, 152), (160, 34, 28); new = FINISH in ('Relic', 'Relic_Rusty'); ruin = FINISH == 'Relic_Rusty'; worn = FINISH == 'DVRT'
    z = zones([(WALL, (152, 163, 143) if new else (123, 128, 116), .72 if new else .36, 0, 'wall'), ((88, 104, 98), (152, 163, 143) if new else (123, 128, 116), .72 if new else .36, 0, 'wall2'), (GREEN, (38, 66, 58) if new else (43, 54, 48), .72 if new else .36, 0, 'green'), (BLACK, (25, 27, 29) if new else (32, 32, 31), .66 if new else .40, 0, 'black'), (BRASS, (196, 158, 92) if new else (128, 106, 74), .74 if new else .50, .72, 'brass'), (STEEL, (178, 180, 181) if new else (120, 120, 118), .74 if new else .52, .72, 'steel'), (RED, (158, 24, 18) if new else (118, 33, 29), .78 if new else .46, 0, 'red'), ((240, 236, 226), (238, 234, 222) if new else (194, 189, 173), .6, 0, 'white'), ((28, 56, 70), (24, 52, 72) if new else (34, 48, 56), .28, 0, 'seat'), ((228, 182, 20), (232, 176, 16), .6, 0, 'yellow'), ((4, 4, 4), (9, 9, 10), .4, 0, 'dead')])
    wall = np.clip(z['wall'] + z['wall2'], 0, 1); green, black, brass, steel, red = (z[q] for q in ('green', 'black', 'brass', 'steel', 'red')); painted = np.clip(wall + green + black + red, 0, 1); shell = is_('cab_shell', 'cab_door', 'rear_door', 'roof_hatch', 'cab_front_window')
    edge = 2.400 + 0 * Y; dado = wall * shell * (1 - S(edge - .003, edge + .003, Y)); stripe = wall * shell * S(edge - .003, edge + .001, Y) * (1 - S(edge + .017, edge + .021, Y)); roof = wall * shell * S(-.35, -.6, ny) * (Y > 3.2); floor = black * shell * (up > .7) * (Y < 1.5)
    outside = is_('cab_front_window') * (Nn[:, 2] > .15); coat((24, 26, 30) if new else (31, 30, 28) if worn else (137, 137, 141), outside * 1., .5 if new else .3, 0)
    if FINISH != 'Null':
        coat((44, 74, 62) if new else (50, 63, 55), dado, .74 if new else .34); coat((188, 156, 84) if new else (112, 101, 74), stripe, .7 if new else .34); coat((224, 219, 200) if new else (156, 152, 138), roof, .6 if new else .26)
    dirt = S(.40, .70, .55 * wide + .45 * mid)
    if new: rgb *= (.96 + .08 * wide)[:, None]; coat((40, 34, 28), painted * .30 * (1 - A) * S(.35, .65, mid), .4); sm *= .93 + .10 * mid; height = .03 * noise(70, 9)
    if worn:
        cloud = fbm(3.1, 31, 5); rgb *= (1 + .22 * (cloud - .5) + .10 * (fine - .5))[:, None]; coat((52, 50, 45), wall * (1 - A) * .62 * (.4 + .6 * mid), .18); coat((44, 42, 38), painted * S(2.0, 1.4, Y) * (.22 + .6 * mid), .16)
        flow = S(.52, .82, noise((9, .5, 9), 21) * .7 + noise((21, 1.2, 21), 23) * .3) * side * S(.42, .66, fbm(2.2, 25)) * (1 - S(.10, .40, E)); coat((58, 56, 50), wall * flow * .40, .28); coat((34, 33, 31), roof * S(.35, .75, wide) * .66 + wall * S(3.0, 3.6, Y) * .34 * mid, .14)                    # hand grease, smoke under the roof, runs down the walls
        hand = np.exp(-((Y - 2.42) / .22) ** 2) * wall * S(.45, .7, mid); coat((50, 47, 41), hand * .34, .58); chip = S(.28, .60, E) * S(.49, .60, .5 * fine + .5 * mid) * (1 - .9 * is_('cab_front_window')); coat((104, 103, 98), painted * chip * .48, .44, .6); under = np.exp(-U / .22) * side * (U < 8); rust = M(np.tile(c(44, 37, 32), (len(P), 1)), c(70, 53, 43), S(.35, .7, fine)); deep = S(.40, .15, A) * S(1.95, 1.45, Y)
        coat(rust, painted * (S(.56, .74, fbm(8, 41, 5)) * deep * .55 + under * S(.62, .80, noise((29, 1.6, 29), 51)) * .26 * (1 - .6 * black)), .1); coat((62, 52, 37), brass * (.26 + .55 * (1 - A)) * S(.3, .7, mid), .32, .7); coat((50, 48, 44), steel * (1 - A) * .55, .28, .5); coat((52, 50, 46), black * (1 - floor) * S(.45, .75, mid) * .30 * up, .12); sm = np.clip(sm * (.74 + .52 * fine), .03, .9); height = -.25 * chip + .06 * noise(55, 9)
    if ruin:
        # The same cab years later: paint lifting off the walls in flakes, rust from the floor up, a smoked roof, brass gone brown. Dials and warning colours stay readable.
        big, cloud, drip = fbm(.9, 91, 3), fbm(3.4, 92, 5), fbm((9, 2.2, 9), 93, 4); speck = fbm(23, 94, 3); free = S(.16, .78, A); bare = M(M(np.tile(c(46, 36, 30), (len(P), 1)), c(88, 65, 50), S(.36, .66, cloud)), c(140, 81, 38), S(.56, .74, speck) * .6)
        F = .5 + .9 * (big - .5) + 1.0 * (cloud - .5) + .95 * (drip - .5) + .45 * (fine - .5) - .16 * S(2.1, 1.4, Y) * shell - .14 * S(.30, .60, E) - .12 * (1 - free) - .30 * floor; T = .425; coats = np.clip(wall + green + black, 0, 1); left = np.where(coats > .3, S(T - .012, T + .012, F), 1); under = S(T - .050, T - .028, F) * (1 - left) * coats
        rgb = M(rgb, rgb * .62 + c(84, 82, 70) * .38, np.clip(.75 + .8 * (cloud - .5), 0, 1) * coats); sm = sm - .30 * coats * sm; coat(bare, coats * (1 - left), .10, 0); coat((138, 133, 122), under * (.45 + .5 * mid), .16, 0)
        coat((66, 47, 35), coats * side * S(.58, .82, noise((29, 1.6, 29), 51)) * S(.40, .62, fbm(2.2, 25)) * .55, .10); coat((30, 28, 26), roof * np.clip(.35 + 1.2 * (wide - .4), 0, .85) + wall * S(2.9, 3.6, Y) * .42 * mid, .10); coat((50, 46, 40), coats * S(2.0, 1.4, Y) * (.2 + .5 * mid), .10); coat((22, 20, 18), coats * (1 - free) * .60, .10)
        coat((70, 57, 38), brass * (.45 + .5 * mid), .30, .5); coat((82, 72, 63), steel * (.45 + .5 * mid), .28, .4); coat((92, 34, 27), red * .6, .3); coat((200, 188, 158), z['white'] * .45, .4); coat((60, 58, 53), z['seat'] * .5, .15); sm = np.clip(sm * (.75 + .5 * fine), .03, .8); height = (.30 * left + .12 * under + .10 * fine) * coats
    if FINISH == 'Null':
        tone = 137 + 14 * (wide - .5) + 8 * (fine - .5); prime = np.clip(wall + green + black * shell * (1 - floor) + black * (~shell), 0, 1) * (1 - z['seat']); coat(np.stack([tone, tone, tone * 1.03], 1).astype(np.float32) / 255, prime, .33, 0); fill = fbm(4.2, 81, 5); spot = S(.632, .660, fill); coat((157, 151, 143), prime * spot * .85, .16, 0); coat((96, 92, 88), prime * .4 * (1 - A), .2); coat((150, 148, 146), prime * S(.35, .6, E) * S(.5, .62, mid) * .5, .5, .8); height = .16 * spot * prime + .05 * fine
# ---- back to a sheet; unused pixels keep the old zones in the new colours, then edges are bled outwards, never into a patch of another colour (small parts such as gauge rings sit on a single pixel)
def sheet(v, fallback):
    a = np.array(fallback, np.float32); a[on] = v; have = on.copy()
    for _ in range(10):
        s = np.zeros_like(a); n = np.zeros(on.shape, np.float32)
        for q in ((0, 1), (0, -1), (1, 0), (-1, 0)): h = np.roll(have, q, (0, 1)) & (np.abs(np.roll(old[..., :3], q, (0, 1)) - old[..., :3]).max(2) < .10); s += np.roll(a, q, (0, 1)) * h[..., None]; n += h
        f = ~have & (n > 0); a[f] = s[f] / n[f][:, None]; have |= f
    return a
lut = old[..., :3].reshape(-1, 3); q = (O * 15.99).astype(int); key = q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2]; cnt = np.bincount(key, minlength=4096).astype(np.float32); full = np.c_[rgb, me, sm]; mean = np.stack([np.bincount(key, full[:, i], 4096) for i in range(5)], 1) / np.maximum(cnt, 1)[:, None]
u = np.array([[i >> 8, i >> 4 & 15, i & 15] for i in range(4096)]); have = np.nonzero(cnt > 30)[0]; best = have[((u[:, None] - u[None, have]) ** 2).sum(2).argmin(1)]; lq = (lut * 15.99).astype(int); back = mean[best[lq[:, 0] * 256 + lq[:, 1] * 16 + lq[:, 2]]].reshape(N, N, 5)
full = sheet(full, back); hh = sheet(height[:, None], np.zeros((N, N, 1)))[..., 0]; os.makedirs(OUT, exist_ok=True); b = lambda a: np.clip(a * 255 + .5, 0, 255).astype(np.uint8)
Image.fromarray(np.dstack([b(full[..., :3]), np.full((N, N), 255, np.uint8)])).save(f'{OUT}/5AT_{SHEET}_albedo.png', compress_level=3); Image.fromarray(np.dstack([b(full[..., 3])] + [np.full((N, N), 255, np.uint8), np.zeros((N, N), np.uint8)] + [b(full[..., 4])])).save(f'{OUT}/5AT_{SHEET}_metallic.png', compress_level=3)
hh = blur(hh); s = .8; dx = (np.roll(hh, -1, 1) - np.roll(hh, 1, 1)) * s; dy = (np.roll(hh, 1, 0) - np.roll(hh, -1, 0)) * s; ok = on & np.roll(on, 1, 0) & np.roll(on, -1, 0) & np.roll(on, 1, 1) & np.roll(on, -1, 1); dx, dy = np.clip(dx, -.6, .6) * ok, np.clip(dy, -.6, .6) * ok; v = np.dstack([-dx, -dy, np.ones_like(dx)]); v /= np.linalg.norm(v, axis=2, keepdims=True); Image.fromarray(b(v * .5 + .5)).save(f'{OUT}/5AT_{SHEET}_normal.png', compress_level=3)
print('W13 painted', SHEET, FINISH, 'smooth %.2f' % sm.mean(), 'bright %.2f' % rgb.mean())
