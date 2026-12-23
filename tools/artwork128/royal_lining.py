"""Fit Royal's retained orange pigment to the physical72mm lining.

Only Royal engine/tender band pixels are modified. Original body-blue paint
character is reconstructed underneath the misplaced old75mm approximation.
The tender's original white wordmark is re-composited over the corrected band.
"""
from pathlib import Path
import json, sys
import numpy as np
from PIL import Image

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'tools/artwork125'))
from white_stripe import author_module, semantics, lining_masks, sha


def original_blue(author, atlas, ids, classes, cfg):
    file = author.BASE / ('WardaleService_' + atlas) / ('5AT_' + atlas + '_albedo.png')
    pixels = np.asarray(Image.open(file).convert('RGBA')).reshape(-1, 4)
    rgb = author.srgb(pixels[ids, :3]); ref = np.tile(author.srgb((30, 57, 118)), (len(ids), 1))
    ref[classes == 10] = author.srgb((236, 152, 26)); ref[classes == 12] = author.srgb((206, 208, 204))
    weights = np.array((.2126, .7152, .0722), 'f4')
    character = np.clip((rgb * weights).sum(1) / np.maximum((ref * weights).sum(1), .008), .18, 1.35)
    return author.srgb(cfg['blue']) * character[:, None]


def repair_royal(pack, evidence):
    pack, evidence = Path(pack), Path(evidence); evidence.mkdir(parents=True, exist_ok=True)
    a = author_module(); cfg = a.SCHEMES['ConceptRoyalBlue']; all_rows = []; masks = {}
    for atlas in ('engine', 'tender'):
        part = evidence / atlas; part.mkdir(exist_ok=True)
        if atlas == 'engine':
            sem = semantics(a); idx, p, n, cls, fair = [sem[k] for k in ('idx', 'P', 'N', 'cls', 'fair')]
            world = p.copy(); world[fair] = a.fairing_sweep(world[fair])
            old_cov = a.sampled_stripe(a.stripe_bitmap(.075), world)
            old = old_cov > .0001
            core, paint, guide = lining_masks(part)
            cab = (~fair) & (abs(p[:, 1] - 2.110) <= .036)
            core.ravel()[idx[cab]] = True; paint.ravel()[idx[cab]] = True
            guide.update(cab_width_m=.072, cab_centre_y=2.110, cab_pixels=int(cab.sum()))
            wordmark = np.zeros(len(idx), 'f4')
        else:
            with np.load(a.GB / 'tender_sem.npz') as z:
                mid, idx, p, n, cls = [z[k] for k in ('mid', 'idx', 'P', 'N', 'cls')]
            names = ['none'] + json.loads((a.GB / 'mesh_ids.json').read_text())
            body = np.array([s.startswith('tender_body') for s in names])[mid]
            good = body & np.isin(cls, (9, 10, 12)) & (abs(n[:, 0]) > .55)
            old_cov = 1 - a.smooth(.075 / 2 - .003, .075 / 2 + .003, abs(p[:, 1] - 2.110))
            old = good & (old_cov > .0001); selected = good & (abs(p[:, 1] - 2.110) <= .036)
            core = np.zeros(4096 * 4096, bool); core[idx[selected]] = True
            core = core.reshape(4096, 4096); paint = core.copy()
            world = p; wordmark = np.zeros(len(idx), 'f4'); logo = a.logo_bitmap()
            for side in (-1, 1):
                wordmark = np.maximum(wordmark, a.logo_coverage(logo, world, n, (0, 1.755, 1.60), .96, side) * good)
            guide = dict(tender_width_m=.072, centre_world_y=2.110)
        ids = idx[old]; blue = original_blue(a, atlas, ids, cls[old], cfg)
        old_mask = np.zeros(4096 * 4096, bool); old_mask[ids] = True
        old_mask = old_mask.reshape(4096, 4096)
        allowed = old_mask | paint
        cover = wordmark[old]
        wordmark_core_ids = idx[wordmark >= .99999]
        folder = pack / ('ConceptRoyalBlue_' + atlas)
        for kind in ('albedo', 'normal', 'metallic'):
            file = folder / ('5AT_' + atlas + '_' + kind + '.png')
            image = Image.open(file); assert image.size == (4096, 4096) and image.mode == 'RGBA'
            before = np.array(image); after = before.copy(); before_sha = sha(file)
            if kind == 'albedo':
                after.reshape(-1, 4)[ids, :3] = a.encoded(blue)
                after[paint, :3] = cfg['stripe']
                if atlas == 'tender':
                    # Preserve the existing white glyph's exact coverage,
                    # including where its raised AT crosses the orange band.
                    rgb = a.srgb(after.reshape(-1, 4)[ids, :3])
                    after.reshape(-1, 4)[ids, :3] = a.encoded(rgb * (1 - cover[:, None]) + a.srgb(cfg['white']) * cover[:, None])
                    assert np.array_equal(before.reshape(-1, 4)[wordmark_core_ids], after.reshape(-1, 4)[wordmark_core_ids])
            elif kind == 'normal':
                after[allowed] = (128, 128, 255, 255)
            else:
                after[allowed] = (0, 255, 0, 168)
            assert np.array_equal(before[~allowed], after[~allowed])
            Image.fromarray(after).save(file, compress_level=6)
            all_rows.append(dict(atlas=atlas, kind=kind, path=str(file), before_sha256=before_sha,
                                 after_sha256=sha(file), edited_pixels=int(np.any(before != after, axis=-1).sum()),
                                 outside_local_band_exact=True, white_wordmark_core_exact=(atlas != 'tender' or kind == 'albedo')))
        Image.fromarray(paint.astype('u1') * 255).save(part / 'orange72mm_mask.png')
        Image.fromarray(old_mask.astype('u1') * 255).save(part / 'removed_old_curve_mask.png')
        guide.update(old_region_pixels=int(old_mask.sum()), orange72mm_pixels=int(core.sum()),
                     padded_paint_pixels=int(paint.sum()), white_wordmark_core_pixels=len(wordmark_core_ids))
        masks[atlas] = guide
    report = dict(status='royal72mm_maps_require_native_review', masks=masks, textures=all_rows,
                  orange_srgb=list(cfg['stripe']), normal_rgba=[128, 128, 255, 255], metallic_rgba=[0, 255, 0, 168],
                  white_wordmark_shape_master_colour_placement_unchanged=True,
                  scope='Only Royal engine/tender band pixels; physical groove mask, no main bundle/UV/AO/runtime edit.')
    (evidence / 'royal-lining-receipt.json').write_text(json.dumps(report, indent=2) + '\n')
    return report
