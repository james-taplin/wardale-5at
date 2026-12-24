"""Draws a vehicle catalogue page the way the game lays it out, without starting the game.

The page's own tree (rectangles, layout groups, pictures, texts) is read from the installed game's files into a work folder by
read.py and is never copied into this project. draw(node, scale) returns a picture."""
import struct, pickle, os
from PIL import Image, ImageDraw, ImageFont, ImageChops

WORK = os.environ.get('W13_PAGES', os.path.join(os.environ.get('TEMP', '.'), 'w5at', 'page'))
FONTS = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
EM, ASC, DESC, LINE, CAP = 56., 59.855, -16.406, 76.262, 40.   # the game's Noto Sans, per 56 px
info = pickle.load(open(f'{WORK}/spr/info.pkl', 'rb')); off = pickle.load(open(f'{WORK}/spr/off.pkl', 'rb'))
own = {}                                                          # pictures that are ours: id -> file
_f = {}; _s = {}


def text_at(b): n = struct.unpack_from('<i', b, 72)[0]; return b[76:76 + n].decode('utf8', 'replace'), 76 + (n + 3) // 4 * 4
def font(px, bold): 
    k = (round(px * 4), bold)
    if k not in _f: _f[k] = ImageFont.truetype(os.path.join(FONTS, 'NotoSans-Bold.ttf' if bold else 'NotoSans-Regular.ttf'), max(1, k[0] / 4))
    return _f[k]
def find(n, kind): return next((b for k, _, b in n['mono'] if k == kind), None)
def on(b): return b is not None and struct.unpack_from('<i', b, 12)[0] & 1


def sprite(pid):
    if pid not in _s:
        if pid in own: _s[pid] = (Image.open(own[pid]).convert('RGBA'), (0, 0, 0, 0))
        else:
            im = Image.open(f'{WORK}/spr/{pid}.png').convert('RGBA'); x, y, w, h, tw, th = off[pid]
            if (round(w), round(h)) != im.size: full = Image.new('RGBA', (round(w), round(h))); full.paste(im, (round(x), round(h - y - im.size[1]))); im = full
            _s[pid] = (im, info[pid][1:])
    return _s[pid]


def layout(n, w, h):
    """Unity's horizontal and vertical layout groups; none of the pages uses size fitters."""
    for kind, ax in (('HorizontalLayoutGroup', 0), ('VerticalLayoutGroup', 1)):
        b = find(n, kind)
        if not on(b): continue
        l, r, t, bt, al = struct.unpack_from('<5i', b, 32); gap = struct.unpack_from('<f', b, 52)[0]; ex, ey, cx, cy, sx, sy = struct.unpack_from('<6i', b, 56)
        kids = [c for c in n['kids'] if c['on'] and 'm_SizeDelta' in c['tr']]; size = (w, h); pad = ((l, r), (t, bt)); expand = (ex, ey); control = (cx, cy); use = (sx, sy)
        out = {id(c): [None] * 4 for c in kids}
        for a in (0, 1):
            inner = size[a] - sum(pad[a]); key = 'xy'[a]; frac = (al % 3 if a == 0 else al // 3) * .5
            def own_size(c):
                if not control[a]: return c['tr']['m_SizeDelta'][key]
                return want(c, a)
            sc = lambda c: c['tr']['m_LocalScale'][key] if use[a] else 1
            if a == ax:
                sizes = [own_size(c) for c in kids]; total = sum(s * sc(c) for s, c in zip(sizes, kids)) + gap * max(0, len(kids) - 1); spare = inner - total; flex = spare / len(kids) if expand[a] and spare > 0 and kids else 0
                pos = pad[a][0] + (spare * frac if not flex else 0)
                if spare < 0: pos = pad[a][0] + spare * frac
                for s, c in zip(sizes, kids):
                    if control[a]: s += flex; out[id(c)][a] = pos; out[id(c)][a + 2] = s; pos += s * sc(c) + gap
                    else: out[id(c)][a] = pos + flex * frac; out[id(c)][a + 2] = s; pos += s * sc(c) + flex + gap
            else:
                for c in kids:
                    s = inner if control[a] and expand[a] else min(inner, own_size(c)) if control[a] else own_size(c)
                    out[id(c)][a] = pad[a][0] + (inner - s * sc(c)) * frac; out[id(c)][a + 2] = s
        return out
    return {}


def want(n, a):
    """Preferred size of something whose size a layout group controls."""
    b = find(n, 'TextMeshProUGUI')
    if on(b): t = Text(b); w = t.width(t.size); return w if a == 0 else t.size * LINE / EM * (t.text.strip('\n').count('\n') + 1)
    for kind, ax in (('HorizontalLayoutGroup', 0), ('VerticalLayoutGroup', 1)):
        b = find(n, kind)
        if on(b):
            p = struct.unpack_from('<4i', b, 32); gap = struct.unpack_from('<f', b, 52)[0]; ctl = struct.unpack_from('<6i', b, 56)[2 + a]; kids = [c for c in n['kids'] if c['on'] and 'm_SizeDelta' in c['tr']]
            v = [want(c, a) if ctl else c['tr']['m_SizeDelta']['xy'[a]] for c in kids]; return (p[0] + p[1] if a == 0 else p[2] + p[3]) + ((sum(v) + gap * max(0, len(v) - 1)) if a == ax else max(v + [0]))
    b = find(n, 'Image')
    if on(b): f, pid = struct.unpack_from('<iq', b, 72); return sprite(pid)[0].size[a] if pid and struct.unpack_from('<i', b, 84)[0] == 0 else 0
    return 0


class Text:
    def __init__(s, b):
        s.text, o = text_at(b); g = lambda f, i: struct.unpack_from('<' + f, b, o + i); s.colour = g('4f', 52); s.size, = g('f', 192); s.auto, s.lo, s.hi, s.style, s.h, s.v = g('iffiii', 204)
        s.chars, s.words, s.line = g('3f', 232); s.wrap = g('i', 256)[0] in (1, 2); s.left = g('f', 356)[0] if len(b) >= o + 360 else 0
        if s.style & 16: s.text = s.text.upper()
        if s.style & 8: s.text = s.text.lower()
        s.bold = s.style & 1
    def width(s, px, t=None): return max(font(px * 4, s.bold).getlength(q) / 4 + s.chars * px / 100 * len(q) for q in (s.text if t is None else t).rstrip('\n').split('\n'))
    def lines(s, px, w):
        out = []
        for para in s.text.rstrip('\n').split('\n'):
            if not s.wrap: out.append(para); continue
            cur = ''
            for word in para.split(' '):
                t = cur + (' ' if cur else '') + word
                if cur and s.width(px, t) > w + .01: out.append(cur); cur = word
                else: cur = t
            out.append(cur)
        return out
    def step(s, px): return px * (LINE / EM + s.line / 100)
    def fits(s, px, w, h): l = s.lines(px, w); return all(s.width(px, q) <= w + .01 for q in l) and px * (ASC - DESC) / EM + s.step(px) * (len(l) - 1) <= h + .01
    def draw(s, im, x, y, w, h, k, alpha=1):
        x += s.left; w -= s.left; px = s.size
        if s.auto:
            px = s.hi
            while px > s.lo and not s.fits(px, w, h): px -= .5
        l = s.lines(px, w); tall = px * (ASC - DESC) / EM + s.step(px) * (len(l) - 1); cap = px * CAP / EM
        base = {256: y + px * ASC / EM, 512: y + (h - tall) / 2 + px * ASC / EM, 1024: y + h - tall + px * ASC / EM, 2048: y + h / 2, 4096: y + (h - tall) / 2 + px * ASC / EM, 8192: y + h / 2 + (cap - s.step(px) * (len(l) - 1)) / 2}.get(s.v, y + px * ASC / EM)
        lay = Image.new('L', im.size); d = ImageDraw.Draw(lay); f = font(px * k, s.bold)
        for q in l:
            ww = s.width(px, q); xx = {2: x + (w - ww) / 2, 4: x + w - ww}.get(s.h, x); cx = xx
            if abs(s.chars) < .01: d.text((cx * k, base * k), q, font=f, fill=255, anchor='ls')
            else:
                for ch in q: d.text((cx * k, base * k), ch, font=f, fill=255, anchor='ls'); cx += f.getlength(ch) / k + s.chars * px / 100
            base += s.step(px)
        c = s.colour; im.paste(Image.new('RGB', im.size, tuple(round(min(1, max(0, v)) * 255) for v in c[:3])), (0, 0), lay.point(lambda v: v * c[3] * alpha)); s.used = px


def picture(im, b, x, y, w, h, k, flipx=False, flipy=False, turn=0):
    c = struct.unpack_from('<4f', b, 44); f, pid = struct.unpack_from('<iq', b, 72); kind, keep = struct.unpack_from('<2i', b, 84); W, H = max(1, round(w * k)), max(1, round(h * k))
    if w <= 0 or h <= 0 or c[3] <= 0: return
    if not pid: s = Image.new('RGBA', (W, H), (255,) * 4)
    else:
        src, bd = sprite(pid)
        if kind == 1 and any(bd):
            m = struct.unpack_from('<f', b, 116)[0] or 1; q = [v / m for v in bd]; fx = min(1, w / (q[0] + q[2])) if q[0] + q[2] else 1; fy = min(1, h / (q[1] + q[3])) if q[1] + q[3] else 1
            L, B, R, T = [round(v * k) for v in (q[0] * fx, q[1] * fy, q[2] * fx, q[3] * fy)]; R = min(R, W - L); T = min(T, H - B); sw, sh = src.size; sx = [0, bd[0], sw - bd[2], sw]; sy = [0, bd[3], sh - bd[1], sh]; dx = [0, L, W - R, W]; dy = [0, T, H - B, H]; s = Image.new('RGBA', (W, H))
            for i in range(3):
                for j in range(3):
                    if dx[i + 1] > dx[i] and dy[j + 1] > dy[j]:
                        a0, a1, b0, b1 = sx[i], sx[i + 1], sy[j], sy[j + 1]
                        if a1 <= a0: a0, a1 = max(0, a0 - 1), a0 + 1
                        if b1 <= b0: b0, b1 = max(0, b0 - 1), b0 + 1
                        s.paste(src.crop((int(a0), int(b0), int(a1), int(b1))).resize((dx[i + 1] - dx[i], dy[j + 1] - dy[j]), Image.LANCZOS), (dx[i], dy[j]))
        else:
            if keep: r = min(W / src.size[0], H / src.size[1]); nw, nh = max(1, round(src.size[0] * r)), max(1, round(src.size[1] * r)); x += (W - nw) / 2 / k; y += (H - nh) / 2 / k; W, H = nw, nh
            s = src.resize((W, H), Image.LANCZOS)
    if flipx: s = s.transpose(Image.FLIP_LEFT_RIGHT)
    if flipy: s = s.transpose(Image.FLIP_TOP_BOTTOM)
    if turn: s = s.rotate(turn, expand=True, resample=Image.BICUBIC); x -= (s.size[0] - W) / 2 / k; y -= (s.size[1] - H) / 2 / k
    r, g, bl, a = s.split(); mul = lambda ch, v: ch.point(lambda p: p * min(1, max(0, v))); s = Image.merge('RGB', (mul(r, c[0]), mul(g, c[1]), mul(bl, c[2]))); im.paste(s, (round(x * k), round(y * k)), mul(a, c[3]))


def paint(im, n, x, y, w, h, k, sx=1, sy=1, placed=None, report=None, turn=0):
    """x, y, w, h: the parent's rectangle on the page (y down), already scaled by sx, sy."""
    if not n['on']: return
    t = n['tr']
    if 'm_SizeDelta' in t:
        ls = t['m_LocalScale']; import math; turn = (turn + math.degrees(2 * math.atan2(t['m_LocalRotation']['z'], t['m_LocalRotation']['w']))) % 360; X = sx * ls['x']; Y = sy * ls['y']
        if placed: px, py, cw, ch = placed; cx, cy = px * sx, py * sy; W, H = cw, ch; pv = t['m_Pivot']; x, y = x + cx, y + cy
        else:
            a0, a1, p, d, pv = t['m_AnchorMin'], t['m_AnchorMax'], t['m_AnchoredPosition'], t['m_SizeDelta'], t['m_Pivot']; pw, ph = w / abs(sx), h / abs(sy); W = (a1['x'] - a0['x']) * pw + d['x']; H = (a1['y'] - a0['y']) * ph + d['y']
            ax = a0['x'] * pw + (a1['x'] - a0['x']) * pw * pv['x'] + p['x']; ay = a0['y'] * ph + (a1['y'] - a0['y']) * ph * pv['y'] + p['y']; mid = (x + w / 2, y + h / 2)
            ox = x + (ax if sx > 0 else pw - ax) * abs(sx); oy = y + (ph - ay if sy > 0 else ay) * abs(sy); lx = pv['x'] if X > 0 else 1 - pv['x']; ly = 1 - pv['y'] if Y > 0 else pv['y']; x = ox - lx * W * abs(X); y = oy - ly * H * abs(Y)
        w, h, sx, sy = W * abs(X), H * abs(Y), X, Y
    else:   # a plain transform: a point, at its own place from the middle of the parent
        q = t['m_LocalPosition']; x, y, w, h = x + w / 2 + q['x'] * sx, y + h / 2 - q['y'] * sy, 0, 0
    if report is not None: report[n['id']] = (n['name'], x, y, w, h)
    b = find(n, 'Image')
    if on(b): picture(im, b, x, y, w, h, k, sx < 0, sy < 0, turn)
    b = find(n, 'TextMeshProUGUI')
    if on(b):
        q = Text(b)
        if q.text.strip(): q.left *= abs(sx); q.size *= abs(sy); q.lo *= abs(sy); q.hi *= abs(sy); q.draw(im, x, y, w, h, k)
        if report is not None: report[n['id']] += (q.text, getattr(q, 'used', 0), q.lo)
    spots = layout(n, w / abs(sx), h / abs(sy)) if 'm_SizeDelta' in t else {}
    for c in n['kids']: paint(im, c, x, y, w, h, k, sx, sy, spots.get(id(c)), report, turn)


def draw(page, k=1, report=None):
    im = Image.new('RGB', (round(1224 * k), round(1584 * k)), 'white'); canvas = next(c for c in page['kids'] if c['name'].startswith('Template Canvas')); canvas = dict(canvas); canvas['tr'] = dict(canvas['tr'], m_AnchorMin=dict(x=0, y=0), m_AnchorMax=dict(x=1, y=1), m_SizeDelta=dict(x=0, y=0), m_AnchoredPosition=dict(x=0, y=0), m_LocalScale=dict(x=1, y=1, z=1))   # the canvas is the page
    paint(im, canvas, 0, 0, 1224, 1584, k, report=report); return im
