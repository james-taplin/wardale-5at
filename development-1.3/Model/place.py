"""Hands out the free patches of the paint sheets, once all shapes are made and in one fixed order, so that no two parts ever claim the same one.
python place.py OUT      (tools/w13.sh gear runs it; needs numpy and Pillow, not Blender)
Every shape file may have a list of wishes beside it (*.ask.npz, written by build.py). Writes the final paint coordinates into the shapes, and OUT/guests.npz: the corners that had to borrow paint, which bake.py must not let own it, and those with a patch of their own, which always do.
Pieces listed in patches.tsv keep the patch written there: that handing-out was looked at in all finishes and skins, so a change to one part must not move the paint of others. Only new or changed pieces are given a place.
W13_KEEP=1 adds what was newly handed out to the list: only after looking at every finish and running paint/suits.py. Delete a line to have that piece placed again."""
import sys, os, glob, math, numpy as np; from PIL import Image; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from exchange import read, write
class Room:
    """What a paint sheet has room for, at half size, v upwards: which spots look alike in every known skin (signal colours from paint/agree.py; the cab, which few skins touch, goes by its old paint), and the pixels nothing uses any more."""
    def __init__(s, colour, free, smoke=None):
        s.free, s.masks, s.sums, s.full = free, {}, {}, {}; s.colour = colour, colour.copy()               # for free patches, for shared ones
        if smoke is not None: s.colour[1][smoke] = 1, 0, 1                                          # smokebox and chimney are painted black by place: nothing outside them may borrow there
    def fit(s, key, shared, w, h, here):
        """Middle of the nearest patch of w by h pixels of this colour (and still free, unless shared): close by first, then anywhere."""
        n = len(s.free); W, H = int(math.ceil(w)) + 2, int(math.ceil(h)) + 2; full = s.full.setdefault((key, shared), [])
        if W >= n or H >= n or any(W >= a and H >= b for a, b in full): return None                 # nothing smaller fitted either
        for reach in (40, 150, n):
            if reach < n and (W > reach or H > reach): continue
            x0, y0, x1, y1 = max(int(here[0]) - reach, 0), max(int(here[1]) - reach, 0), min(int(here[0]) + reach, n), min(int(here[1]) + reach, n)
            if shared:
                if key not in s.sums: I = np.zeros((n + 1, n + 1), np.int32); I[1:, 1:] = s.masks[key].cumsum(0, dtype=np.int32).cumsum(1, dtype=np.int32); s.sums[key] = I
                I = s.sums[key][y0:y1 + 1, x0:x1 + 1]
            else: a = s.masks[key][y0:y1, x0:x1] & s.free[y0:y1, x0:x1]; I = np.zeros((y1 - y0 + 1, x1 - x0 + 1), np.int32); I[1:, 1:] = a.cumsum(0, dtype=np.int32).cumsum(1, dtype=np.int32)
            if I.shape[0] <= H or I.shape[1] <= W: continue
            y, x = np.nonzero(I[H:, W:] - I[:-H, W:] - I[H:, :-W] + I[:-H, :-W] >= .985 * W * H)
            if len(x): cx, cy = x + x0 + W / 2, y + y0 + H / 2; d = (cx - here[0]) ** 2 + (cy - here[1]) ** 2; j = d.argmin(); return d[j], cx[j], cy[j], W, H
        full.append((W, H)); return None
    def find(s, here, w, h):
        """A patch of the same livery colour near 'here' (uv): free if there is one, otherwise shared. -> middle (uv), turned, scale across and along, shared"""
        n = len(s.free); q = np.clip(np.asarray(here) * n, 0, n - 1); long_ = max(w, h) > 6 * min(w, h)
        keys = []
        for shared in (0, 1):
            key = shared, *(s.colour[shared][int(q[1]), int(q[0])] * 12).round().astype(int).tolist(); keys.append(key)
            if key not in s.masks: s.masks[key] = np.abs(s.colour[shared] - np.array(key[1:], np.float32) / 12).max(2) < .13
        for shared, scales in ((0, (1, .75, .55)), (1, (1, .75, .55)), (0, (.4, .28)), (1, (.4, .28, .18))):
            for k in scales:
                kw, kh = (k if w >= h or not long_ else 1), (k if h > w or not long_ else 1); found = [f + (turn,) for turn in (0, 1) for f in (s.fit(keys[shared], shared, *((w * kw, h * kh) if not turn else (h * kh, w * kw)), q),) if f]
                if found:
                    _, x, y, W, H, turn = min(found)
                    if not shared: s.free[int(y - H / 2):int(y + H / 2) + 1, int(x - W / 2):int(x + W / 2) + 1] = False
                    return np.array([x, y]) / n, turn, kw, kh, shared
        return None


def picture(name): return np.asarray(Image.open(f'{H}/../paint/zones/{name}').convert('RGB').resize((1024, 1024), Image.NEAREST), np.float32)[::-1] / 255
if __name__ == '__main__':
    out = sys.argv[1]; wishes = []; rooms = {}; got = {}; guests = {}; tally = [0, 0, 0]
    for f in sorted(glob.glob(out + '/*.ask.npz')):
        d = np.load(f); wishes += [(-float(w * h), os.path.basename(f)[:-8], i, float(x), float(y), float(w), float(h), str(k), str(d['sheet'])) for i, ((x, y, w, h), k) in enumerate(zip(d['ask'], d['key']))]
    kept = {}; again = {}; listed = H + '/patches.tsv'; moves = {}; keep = os.environ.get('W13_KEEP'); lines = []
    if os.path.exists(listed):
        for row in open(listed, encoding='utf8'): n, *q = row.rstrip('\n').split('\t'); kept[n] = np.array([float(q[0]), float(q[1])]), int(q[2]), float(q[3]), float(q[4]), int(q[5])
    names = {}
    for _, f, i, x, y, w, h, key, sheet in sorted(wishes, key=lambda q: (q[1], q[2])): n = f'{f}|{key}|{x:.4f} {y:.4f} {w:.4f} {h:.4f}'; again[n] = again.get(n, 0) + 1; names[f, i] = f'{n}|{again[n]}'
    def room(sheet):
        if sheet not in rooms: rooms[sheet] = Room(picture('old_cab_albedo.png' if sheet == 'cab' else f'alike_{sheet}.png'), picture(f'room_{sheet}.png')[..., 0] > .5, picture('smoke_engine.png')[..., 0] > .5 if sheet == 'engine' else None)
        return rooms[sheet]
    for _, f, i, x, y, w, h, key, sheet in wishes:                                             # what is listed is taken before anything new is handed out
        r = kept.get(names[f, i])
        if r is None: continue
        if key: got[sheet, key] = r
        if not r[4]: a, b = (w * r[2], h * r[3])[::-1 if r[1] else 1]; n = 1024; X, Y = r[0] * n; W, H_ = math.ceil(a * n) + 2, math.ceil(b * n) + 2; room(sheet).free[max(int(Y - H_ / 2), 0):int(Y + H_ / 2) + 1, max(int(X - W / 2), 0):int(X + W / 2) + 1] = False
    fresh = 0
    for _, f, i, x, y, w, h, key, sheet in sorted(wishes, key=lambda q: (q[7] == '', q[0], q[1], q[2])):          # named patches first, then the largest
        room(sheet); r = kept.get(names[f, i]); fresh += r is None and key != '='
        if r is None: r = (np.array([x, y]), 0, 1, 1, 1) if key == '=' else got.get((sheet, key)) if key else None      # '=': wears the paint of the place it lies on, and never owns it
        if r is None:
            r = rooms[sheet].find((x, y), w * 1024, h * 1024) if max(w, h) * 2048 > 2.5 else (np.array([x, y]), 0, 1, 1, 1)
            if r is None: r = (np.array([x, y]), 0, .001, .001, 1)
            tally[0 if not r[4] else 1 if r[2] > .01 else 2] += 1
            if key and key != '=': got[sheet, key] = r
        lines.append('\t'.join([names[f, i], f'{r[0][0]:.7f}', f'{r[0][1]:.7f}', str(int(r[1])), f'{r[2]:.4f}', f'{r[3]:.4f}', str(int(r[4]))]) + '\n') if key != '=' else None; moves.setdefault(f, []).append((i, np.array([x, y]), r))
    for f, L in moves.items():
        g = read(f'{out}/{f}.mesh'); of = np.load(f'{out}/{f}.ask.npz')['of']; uv = g.uv[0].copy(); shy = []; mine = []
        for i, here, (spot, turn, kw, kh, shared) in L: k = of == i; d = (uv[k][:, :2] - here) * [kw, kh]; uv[k, :2] = spot + (d[:, ::-1] if turn else d); (shy if shared else mine).extend(np.flatnonzero(k).tolist())
        g.uv[0] = uv; write(f'{out}/{f}.mesh', g)
        if shy: guests[f] = np.array(shy)
        if mine: guests['own ' + f] = np.array(mine)
    np.savez_compressed(out + '/guests.npz', **guests); print('W13 paint spots: own', tally[0], 'borrowed', tally[1], 'single colour', tally[2], '| kept', len(lines) - fresh, 'handed out', fresh)
    if keep: open(listed, 'w', encoding='utf8', newline='\n').writelines(sorted(lines)); print('W13 paint spots: list of', len(lines), 'written')
