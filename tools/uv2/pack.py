"""Repack the three 5AT atlases (UV layout 2) from a Unity uv2 dump.

Islands keep their shape and orientation (translate + uniform scale only), so the
imported tangents stay valid. Every island is scaled to one shared texel density
per atlas; LOD and mirrored copies that share UV space move together.

usage: pack.py <uv2_dump_source.bin> <out_dir>
"""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
from uv2lib import read_dump, write_map, is_lod0, world, ATLASES, SIZE

PAD = 8          # texels between islands at 4096 (and 4 to the sheet edge)
MIN_SIDE = 4     # smallest island side in texels


class DSU:
    def __init__(self, n): self.p = list(range(n))

    def find(self, a):
        p = self.p
        while p[a] != a:
            p[a] = p[p[a]]; a = p[a]
        return a

    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a != b: self.p[max(a, b)] = min(a, b)


def components(meshes, atlas):
    """Triangle-connected components of each mesh's submeshes on this atlas."""
    comps = []
    for mi, m in enumerate(meshes):
        tris = [t for a, t in m['subs'] if a == atlas]
        if not tris: continue
        tris = np.concatenate(tris)
        d = DSU(m['vc'])
        for a, b in ((0, 1), (1, 2)):
            for x, y in zip(tris[:, a].tolist(), tris[:, b].tolist()): d.union(x, y)
        root = np.array([d.find(v) for v in tris[:, 0].tolist()])
        for r in np.unique(root):
            sel = tris[root == r]
            comps.append(dict(mesh=mi, tris=sel, verts=np.unique(sel), lod0=is_lod0(m['inst'])))
    return comps


def _raster(meshes, c):
    uv = meshes[c['mesh']]['uv'][c['tris']] * SIZE   # (n,3,2)
    flat = uv.reshape(-1, 2)
    lo = np.clip(np.floor(flat.min(0)).astype(int) - 1, 0, SIZE - 1)
    hi = np.clip(np.ceil(flat.max(0)).astype(int) + 1, 1, SIZE)
    im = Image.new('1', (int(hi[0] - lo[0]), int(hi[1] - lo[1]))); dr = ImageDraw.Draw(im)
    for tri in uv: dr.polygon([(x - lo[0], y - lo[1]) for x, y in tri], fill=1)
    c['bbox'] = (flat.min(0) / SIZE, flat.max(0) / SIZE)
    return lo, hi, np.asarray(im, bool), uv


def _grow(label, steps):
    lab = label.copy()
    for _ in range(steps):
        z = lab == 0
        if not z.any(): break
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(lab, (dy, dx), (0, 1))
            take = z & (sh > 0) & (lab == 0)
            lab[take] = sh[take]
    return lab


def merge_shared_space(meshes, comps):
    """Union LOD0 components whose UV footprints overlap (mirrored/shared copies),
    then attach every LOD component to the LOD0 island(s) under it."""
    label = np.zeros((SIZE, SIZE), np.int32)
    d = DSU(len(comps))
    lod0 = [i for i, c in enumerate(comps) if c['lod0']]
    lods = [i for i, c in enumerate(comps) if not c['lod0']]
    for ci in lod0:
        lo, hi, mask, _ = _raster(meshes, comps[ci])
        region = label[lo[1]:hi[1], lo[0]:hi[0]]
        hits = np.unique(region[mask]); hits = hits[hits > 0]
        for h in hits: d.union(ci, int(h) - 1)
        region[mask & (region == 0)] = ci + 1
    grown = _grow(label, 3)          # < half of the 8-texel layout-1 padding
    strays = []
    for ci in lods:
        c = comps[ci]; _, _, _, uv = _raster(meshes, c)
        pts = np.concatenate([uv.reshape(-1, 2), uv.mean(1)])
        ix = np.clip(pts.astype(int), 0, SIZE - 1)
        hits = np.unique(grown[ix[:, 1], ix[:, 0]]); hits = hits[hits > 0]
        if not len(hits): strays.append(ci); continue
        for h in hits: d.union(ci, int(h) - 1)
    # Remaining strays: closest LOD0 component of the same base part.
    base = lambda i: meshes[comps[i]['mesh']]['name'].split('_LOD')[0]
    for ci in strays:
        cands = [j for j in lod0 if base(j) == base(ci)] or lod0
        cc = sum(comps[ci]['bbox']) / 2
        j = min(cands, key=lambda j: float(((sum(comps[j]['bbox']) / 2 - cc) ** 2).sum()))
        d.union(ci, j)
    groups = {}
    for i in range(len(comps)): groups.setdefault(d.find(i), []).append(i)
    return list(groups.values()), len(strays)


def visibility(meshes, comp):
    """Relative texel budget: undersides and faces turned in between the frames get less."""
    m = meshes[comp['mesh']]; v, n, _ = world(m)
    p = v[comp['tris']]; c = p.mean(1)
    fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    area = 0.5 * np.linalg.norm(fn, axis=1); fn /= np.maximum(2 * area[:, None], 1e-12)
    # Unity car space: x lateral, y up, z along the car.
    w = np.ones(len(c))
    w[fn[:, 1] < -0.6] = 0.45
    inward = (fn[:, 0] * np.sign(c[:, 0]) < -0.6) & (np.abs(c[:, 0]) < 1.1) & (c[:, 1] < 2.0)
    w[inward] = np.minimum(w[inward], 0.55)
    return float((w * area).sum() / max(area.sum(), 1e-12))


def tri_areas(meshes, comp):
    m = meshes[comp['mesh']]; v, _, _ = world(m)
    p = v[comp['tris']]; u = m['uv'][comp['tris']].astype(np.float64)
    a3 = 0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1).sum()
    e1 = u[:, 1] - u[:, 0]; e2 = u[:, 2] - u[:, 0]
    a2 = 0.5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum()
    return a3, a2


def skyline(rects, W, H):
    """Bottom-left skyline packing. rects: list of (w,h). Returns positions or None."""
    order = sorted(range(len(rects)), key=lambda i: (-rects[i][1], -rects[i][0]))
    sky = [(0, 0, W)]            # (x, y, width) segments
    pos = [None] * len(rects)
    for i in order:
        w, h = rects[i]
        best = None
        for s in range(len(sky)):
            x = sky[s][0]
            if x + w > W: break
            y = 0; span = 0; k = s
            while span < w:
                y = max(y, sky[k][1]); span += sky[k][2]; k += 1
                if span < w and k >= len(sky): y = None; break
            if y is None: break
            if y + h <= H and (best is None or (y + h, x) < (best[1] + h, best[0])): best = (x, y, s)
        if best is None: return None
        x, y, s = best; pos[i] = (x, y)
        # Replace covered skyline segments with the new top edge.
        new = [(x, y + h, w)]
        end = x + w; rest = []
        for seg in sky:
            sx, sy, sw = seg
            if sx + sw <= x or sx >= end: rest.append(seg); continue
            if sx < x: rest.append((sx, sy, x - sx))
            if sx + sw > end: rest.append((end, sy, sx + sw - end))
        sky = sorted(rest + new)
        merged = []
        for seg in sky:
            if merged and merged[-1][1] == seg[1] and merged[-1][0] + merged[-1][2] == seg[0]:
                merged[-1] = (merged[-1][0], seg[1], merged[-1][2] + seg[2])
            else: merged.append(seg)
        sky = merged
    return pos


CELL = 4
GRID = SIZE // CELL


def island_cells(isl, tris, sc):
    """Island outline at scale sc, grown by PAD/2 texels, as a CELL-quantised mask."""
    m = PAD // 2
    size = (isl['hi'] - isl['lo']) * SIZE * sc
    w = int(np.ceil(size[0])) + 2 * m + 2; h = int(np.ceil(size[1])) + 2 * m + 2
    w += (-w) % CELL; h += (-h) % CELL
    im = Image.new('1', (w, h)); dr = ImageDraw.Draw(im)
    for t in tris:
        p = (t - isl['lo']) * SIZE * sc + m
        for tri in p: dr.polygon([tuple(q) for q in tri], fill=1, outline=1)
    a = np.asarray(im, bool).copy()
    for axis in (0, 1):
        b = a.copy()
        for k in range(1, m + 1):
            b |= np.roll(a, k, axis) | np.roll(a, -k, axis)
        a = b
    cells = a.reshape(h // CELL, CELL, w // CELL, CELL).any((1, 3))
    return cells, m


def shape_pack(islands, tris, D):
    occ = np.zeros((GRID, GRID), bool)
    items = []
    for k, isl in enumerate(islands):
        sc = D / isl['density'] if isl['density'] else 1.0
        cells, m = island_cells(isl, tris[k], sc)
        if cells.shape[0] > GRID or cells.shape[1] > GRID: return None
        fill = cells.mean()
        items.append((k, cells, m, cells.size > 400 and fill < 0.85))
    pos = [None] * len(islands)
    big = sorted([it for it in items if it[3]], key=lambda it: -it[1].sum())
    small = sorted([it for it in items if not it[3]], key=lambda it: (-it[1].shape[0], -it[1].shape[1]))
    for k, cells, m, _ in big:
        h, w = cells.shape
        kern = np.zeros((GRID, GRID)); kern[:h, :w] = cells
        corr = np.fft.irfft2(np.fft.rfft2(occ.astype(np.float64)) * np.conj(np.fft.rfft2(kern)), s=(GRID, GRID))
        free = corr[:GRID - h + 1, :GRID - w + 1] < 0.5
        ys, xs = np.nonzero(free)
        if not len(ys): return None
        j = np.argmin(ys * GRID + xs); y, x = int(ys[j]), int(xs[j])
        occ[y:y + h, x:x + w] |= cells
        pos[k] = ((x * CELL + m, y * CELL + m), None)
    integ = None
    for k, cells, m, _ in small:
        h, w = cells.shape
        if integ is None:
            integ = np.zeros((GRID + 1, GRID + 1), np.int32); integ[1:, 1:] = occ.cumsum(0).cumsum(1)
        win = integ[h:, w:] - integ[:-h, w:] - integ[h:, :-w] + integ[:-h, :-w]
        ys, xs = np.nonzero(win == 0)
        if not len(ys): return None
        j = np.argmin(ys * GRID + xs); y, x = int(ys[j]), int(xs[j])
        occ[y:y + h, x:x + w] = True
        integ[y + 1:, x + 1:] += np.minimum(np.arange(1, GRID - y + 1)[:, None], h) * np.minimum(np.arange(1, GRID - x + 1)[None, :], w) - 0
        pos[k] = ((x * CELL + m, y * CELL + m), None)
    return pos


def pack_atlas(meshes, atlas):
    comps = components(meshes, atlas)
    groups, strays = merge_shared_space(meshes, comps)
    islands = []
    for g in groups:
        lo = np.min([comps[i]['bbox'][0] for i in g], 0); hi = np.max([comps[i]['bbox'][1] for i in g], 0)
        a3 = a2 = 0.0; wsum = 0.0
        for i in g:
            if comps[i]['lod0']:
                x, y = tri_areas(meshes, comps[i]); a3 += x; a2 += y
                wsum += (visibility(meshes, comps[i]) if atlas != 2 else 1.0) * x
        vis = wsum / a3 if a3 > 1e-10 else 1.0
        dens = float(SIZE * np.sqrt(a2 / a3) / vis) if a3 > 1e-10 and a2 > 1e-14 else None
        islands.append(dict(comps=g, lo=lo, hi=hi, area3d=a3, density=dens, visibility=vis))
    def rects_for(D):
        out = []
        for isl in islands:
            sc = D / isl['density'] if isl['density'] else 1.0
            size = (isl['hi'] - isl['lo']) * SIZE * sc
            isl['scale'] = sc
            out.append((int(np.ceil(max(size[0], MIN_SIDE))) + PAD, int(np.ceil(max(size[1], MIN_SIDE))) + PAD))
        return out
    # Feasible starting density from rectangle skyline packing.
    lo_d, hi_d = 10.0, 4000.0
    for _ in range(16):
        D = (lo_d + hi_d) / 2
        if skyline(rects_for(D), SIZE - PAD, SIZE - PAD) is None: hi_d = D
        else: lo_d = D
    tris = [[meshes[comps[ci]['mesh']]['uv'][comps[ci]['tris']].astype(np.float64) for ci in isl['comps']] for isl in islands]
    best = None; lo_d, hi_d = lo_d, lo_d * 2.2
    for it in range(9):
        D = lo_d if best is None else (lo_d + hi_d) / 2
        pos = shape_pack(islands, tris, D)
        print(f'   shape pack {D:.1f} px/m ->', 'ok' if pos else 'full', flush=True)
        if pos is None: hi_d = D
        else: lo_d = D; best = (D, pos)
        if best is None: raise SystemExit('shape packer failed at the skyline density')
    D, pos = best
    rects_for(D)
    rects = rects_for(D)
    for isl, (p, _), r in zip(islands, pos, rects):
        isl['new_lo'] = np.array(p, float) / SIZE
        isl['rect'] = ((0, 0), r)
    return comps, islands, D, strays


def main(dump, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    meshes = read_dump(dump)
    newuv = [m['uv'].astype(np.float64).copy() for m in meshes]
    owner = [np.full(m['vc'], -1, np.int64) for m in meshes]
    report = dict(dump=str(dump), pad=PAD, atlases={})
    layout = {}
    for ai, atlas in enumerate(ATLASES):
        comps, islands, D, strays = pack_atlas(meshes, ai)
        before = [isl['density'] for isl in islands if isl['density']]
        layout[atlas] = []
        for k, isl in enumerate(islands):
            for ci in isl['comps']:
                c = comps[ci]; m = c['mesh']; v = c['verts']
                clash = owner[m][v]; clash = clash[(clash >= 0) & (clash != ai * 100000 + k)]
                if len(clash): raise SystemExit(f'vertex shared by two islands/atlases in {meshes[m]["name"]}')
                owner[m][v] = ai * 100000 + k
                newuv[m][v] = (meshes[m]['uv'][v] - isl['lo']) * isl['scale'] + isl['new_lo']
            layout[atlas].append(dict(lo=isl['lo'].tolist(), hi=isl['hi'].tolist(), scale=float(isl['scale']),
                                      new_lo=isl['new_lo'].tolist(), visibility=float(isl.get('visibility',1.0)), density_before=float((isl['density'] or 0)*isl.get('visibility',1.0)), density_after=float(D*isl.get('visibility',1.0)),
                                      meshes=sorted({meshes[comps[ci]['mesh']]['name'] for ci in isl['comps']})))
        used = sum((r[1][0]) * (r[1][1]) for r in (isl['rect'] for isl in islands)) / SIZE ** 2
        report['atlases'][atlas] = dict(islands=len(islands), components=len(comps), lod_strays_snapped=strays,
                                        density_px_per_m=round(D, 1), before_median=round(float(np.median(before)), 1),
                                        before_min=round(float(np.min(before)), 1), rect_fill=round(used, 3))
        print(atlas, report['atlases'][atlas], flush=True)
    entries = [(m['key'], newuv[i].astype(np.float32)) for i, m in enumerate(meshes)]
    for i, m in enumerate(meshes):
        u = newuv[i][owner[i] >= 0]
        if len(u) and (u.min() < 0 or u.max() > 1): raise SystemExit('UV outside sheet: ' + m['name'])
    write_map(out / 'uv2_map.bin', entries)
    (out / 'uv2_layout.json').write_text(json.dumps(layout))
    (out / 'uv2_pack_report.json').write_text(json.dumps(report, indent=2))
    # Island preview for each atlas.
    for ai, atlas in enumerate(ATLASES):
        im = Image.new('RGB', (2048, 2048), (24, 26, 30)); dr = ImageDraw.Draw(im)
        rng = np.random.default_rng(1)
        for i, m in enumerate(meshes):
            if not is_lod0(m['inst']): continue
            for a, tris in m['subs']:
                if a != ai: continue
                col = tuple(int(c) for c in rng.integers(70, 255, 3))
                for tri in newuv[i][tris]:
                    dr.polygon([(x * 2048, (1 - y) * 2048) for x, y in tri], fill=col)
        im.save(out / f'uv2_{atlas}_islands.png')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
