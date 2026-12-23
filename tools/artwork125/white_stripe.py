"""Fit White Line engine paint to the actual native72mm lining geometry.

Only White Line engine/tender albedo/normal/metallic PNGs change. The old145mm
approximate curve is removed from the fairing, then donor groups7615/7923
receive continuous clean paint. Cab/tender bands match its72mm width. No
model, UV, AO, shader or runtime edits.
"""
from pathlib import Path
import argparse, hashlib, importlib.util, json, shutil, sys
import numpy as np
from PIL import Image, ImageFilter

R = Path(__file__).resolve().parents[2]
WORK = R / 'skins/Projects/5AT_Artwork_Concept_Liveries_4K_Work'
sys.path.insert(0, str(R / 'tools/artwork124'))
from front_textures import donor_groups, raster, read_rows

GROUPS = {'right': 7615, 'left': 7923}
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def author_module():
    path = WORK / 'author_artwork_liveries.py'
    spec = importlib.util.spec_from_file_location('white125_original_author', path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def semantics(author):
    cache = R / 'reference/cp125_white_stripe/legacy_stripe_sem.npz'
    if cache.exists():
        with np.load(cache) as z:
            return {k: z[k] for k in ('idx', 'P', 'N', 'cls', 'mid', 'fair', 'cov')}
    names = ['none'] + json.loads((author.GB / 'mesh_ids.json').read_text())
    with np.load(author.GB / 'engine_sem.npz') as z:
        mid, idx, p, n, cls = [z[k] for k in ('mid', 'idx', 'P', 'N', 'cls')]
    fair = np.array(['fairing_valance' in s for s in names])[mid]
    cab = np.array([s.startswith(('cab_shell', 'cab_door', 'cab_rear_door')) for s in names])[mid]
    sel = ((fair | cab) & np.isin(cls, (9, 10, 12)) & (abs(n[:, 0]) > .55))
    result = dict(idx=idx[sel], P=p[sel], N=n[sel], cls=cls[sel], mid=mid[sel], fair=fair[sel])
    world = result['P'].copy(); world[result['fair']] = author.fairing_sweep(world[result['fair']])
    result['cov'] = author.sampled_stripe(author.stripe_bitmap(.145), world)
    cache.parent.mkdir(exist_ok=True); np.savez_compressed(cache, **result)
    return result


def lining_masks(evidence):
    uv, tri, labels = donor_groups()
    selected = np.isin(labels[tri[:, 0]], list(GROUPS.values()))
    core = raster(uv, tri[selected], 4096)
    protected = raster(uv, tri[~selected], 4096)
    for row in read_rows():
        if row['atlas'] != 'engine' or '/fairing_valance/' in row['name'] or 'Artwork106_front_shell_LOD0' in row['name']:
            continue
        protected |= raster(row['uv'], row['tri'], 4096)
    assert not (core & protected).any(), 'Lining chart overlaps other real engine surfaces'
    grown = np.asarray(Image.fromarray(core).filter(ImageFilter.MaxFilter(17)))
    active = grown & ~protected
    Image.fromarray(core.astype('u1') * 255).save(evidence / 'native_lining_core_4096.png')
    Image.fromarray(active.astype('u1') * 255).save(evidence / 'native_lining_padded_4096.png')
    rows = []
    for side, group in GROUPS.items():
        faces = tri[labels[tri[:, 0]] == group]
        assert len(faces) == 256
        rows.append(dict(side=side, group=group, triangles=len(faces),
                         uv_min=uv[labels == group].min(0).tolist(), uv_max=uv[labels == group].max(0).tolist()))
    return core, active, dict(groups=rows, actual_width_m=.072, core_pixels=int(core.sum()),
                             padded_pixels=int(active.sum()), maximum_padding_px=8,
                             protected_core_overlap_pixels=0, excluded_padding_pixels=int((grown & protected).sum()))


def repair_folder(folder, evidence, include_cab=True):
    """Explicit recipe operation; caller supplies a fresh mutable working folder."""
    folder, evidence = Path(folder), Path(evidence); evidence.mkdir(parents=True, exist_ok=True)
    assert folder.name == 'ConceptWhiteLine_engine'
    author = author_module(); cfg = author.SCHEMES['ConceptWhiteLine']; sem = semantics(author)
    core, lining, mask_report = lining_masks(evidence)
    idx, p, n, cls, fair, cov = [sem[k] for k in ('idx', 'P', 'N', 'cls', 'fair', 'cov')]
    assert len(idx) == len(np.unique(idx)) and np.isfinite(p).all()
    world = p.copy(); world[fair] = author.fairing_sweep(world[fair])
    # The wordmark and its red stroke use the original author coordinates.
    logo = author.logo_bitmap(); wordmark = np.zeros(4096 * 4096, bool)
    for side in (-1, 1):
        cover = author.logo_coverage(logo, world, n, (0, 1.615, 5.12), .235, side, stroke=17)
        wordmark[idx[cover > .0001]] = True
    wrong = (cov > .0001) & (True if include_cab else fair)
    old_band = np.zeros(4096 * 4096, bool); old_band[idx[wrong]] = True
    cab = (~fair) & (abs(p[:, 1] - 2.110) <= .036) if include_cab else np.zeros(len(idx), bool)
    cab_mask = np.zeros(4096 * 4096, bool); cab_mask[idx[cab]] = True
    cab_mask = cab_mask.reshape(4096, 4096)
    core |= cab_mask; lining |= cab_mask
    mask_report['cab_paint_width_m'] = .072 if include_cab else None
    mask_report['cab_centre_world_y'] = 2.110 if include_cab else None
    mask_report['cab_core_pixels'] = int(cab_mask.sum())
    assert not (lining.ravel() & wordmark).any(), 'Physical stripe intersects the protected wordmark'
    old_band &= ~wordmark
    selected_rows = wrong & ~wordmark[idx]
    ids = idx[selected_rows]; classes = cls[selected_rows]
    # Reconstruct the exact pre-stripe body-blue author calculation only in
    # the former misplaced white region; existing blue elsewhere stays exact.
    base_file = author.BASE / 'WardaleService_engine/5AT_engine_albedo.png'
    base = np.asarray(Image.open(base_file).convert('RGBA')).reshape(-1, 4)
    rgb = author.srgb(base[ids, :3])
    ref = np.tile(author.srgb((30, 57, 118)), (len(ids), 1))
    ref[classes == 10] = author.srgb((236, 152, 26)); ref[classes == 12] = author.srgb((206, 208, 204))
    luminance = np.array((.2126, .7152, .0722), np.float32)
    character = np.clip((rgb * luminance).sum(1) / np.maximum((ref * luminance).sum(1), .008), .18, 1.35)
    restored_blue = author.encoded(author.srgb(cfg['blue']) * character[:, None])
    normal_metal = old_band.reshape(4096, 4096) | lining
    normal_metal.ravel()[wordmark] = False
    rows = []; original = {}
    for kind in ('albedo', 'normal', 'metallic'):
        file = folder / ('5AT_engine_' + kind + '.png'); image = Image.open(file)
        assert image.size == (4096, 4096) and image.mode == 'RGBA'
        before = np.array(image); after = before.copy(); original[kind] = sha(file)
        if kind == 'albedo':
            flat = after.reshape(-1, 4); flat[ids, :3] = restored_blue
            after[lining, :3] = cfg['stripe']
            allowed = old_band.reshape(4096, 4096) | lining
        elif kind == 'normal':
            after[normal_metal] = (128, 128, 255, 255); allowed = normal_metal
        else:
            # Nonmetallic maintained paint, with restrained constant gloss.
            # Fine paint grain remains the native tiled detail map.
            after[normal_metal] = (0, 255, 0, 168); allowed = normal_metal
        assert np.array_equal(before[~allowed], after[~allowed])
        assert np.array_equal(before.reshape(-1, 4)[wordmark], after.reshape(-1, 4)[wordmark])
        Image.fromarray(after).save(file, compress_level=6)
        rows.append(dict(kind=kind, path=str(file), before_sha256=original[kind], after_sha256=sha(file),
                         edited_pixels=int(np.any(before != after, axis=-1).sum()),
                         outside_local_repair_exact=True, red_yellow_wordmark_exact=True,
                         core_min=after[core].min(0).tolist(), core_max=after[core].max(0).tolist()))
    Image.fromarray(old_band.reshape(4096, 4096).astype('u1') * 255).save(evidence / 'removed_wrong_white_region_4096.png')
    Image.fromarray(wordmark.reshape(4096, 4096).astype('u1') * 255).save(evidence / 'protected_wordmark_4096.png')
    report = dict(status='white_stripe_maps_repaired_requires_actual_native_render', masks=mask_report,
                  original_wrong_width_m=.145, original_approximate_curve_retired_for_fairing=True,
                  physical_lining_footprints_used=True, white_srgb=list(cfg['stripe']),
                  normal_rgba=[128, 128, 255, 255], metallic_rgba=[0, 255, 0, 168],
                  wordmark_protected_pixels=int(wordmark.sum()), restored_blue_pixels=len(ids),
                  existing_blue_outside_former_white_region_exact=True,
                  cab_band_corrected_to72mm=include_cab, textures=rows,
                  source_base_albedo=str(base_file), source_base_albedo_sha256=sha(base_file),
                  guide_npz_sha256=sha(R / 'reference/cp112_part2/fairing-donor.npz'),
                  scope='Only White Line engine albedo/normal/metallic. No AO, UV, mesh, shader, runtime, installation or other theme edit.')
    (evidence / 'white-stripe-repair.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


def repair_tender_folder(folder, evidence):
    """Match only White Line tender's side band to the72mm engine lining."""
    folder, evidence = Path(folder), Path(evidence); evidence.mkdir(parents=True, exist_ok=True)
    assert folder.name == 'ConceptWhiteLine_tender'
    author = author_module(); cfg = author.SCHEMES['ConceptWhiteLine']
    names = ['none'] + json.loads((author.GB / 'mesh_ids.json').read_text())
    with np.load(author.GB / 'tender_sem.npz') as z:
        mid, idx, p, n, cls = [z[k] for k in ('mid', 'idx', 'P', 'N', 'cls')]
    body = np.array([s.startswith('tender_body') for s in names])[mid]
    good = body & np.isin(cls, (9, 10, 12)) & (abs(n[:, 0]) > .55)
    old_cov = 1 - author.smooth(.145 / 2 - .003, .145 / 2 + .003, abs(p[:, 1] - 2.110))
    old = good & (old_cov > .0001); new = good & (abs(p[:, 1] - 2.110) <= .036)
    ids, classes = idx[old], cls[old]
    old_mask = np.zeros(4096 * 4096, bool); old_mask[ids] = True
    new_mask = np.zeros(4096 * 4096, bool); new_mask[idx[new]] = True
    old_mask = old_mask.reshape(4096, 4096); new_mask = new_mask.reshape(4096, 4096)
    assert not (new_mask & ~old_mask).any()
    base_file = author.BASE / 'WardaleService_tender/5AT_tender_albedo.png'
    base = np.asarray(Image.open(base_file).convert('RGBA')).reshape(-1, 4)
    rgb = author.srgb(base[ids, :3]); ref = np.tile(author.srgb((30, 57, 118)), (len(ids), 1))
    ref[classes == 10] = author.srgb((236, 152, 26)); ref[classes == 12] = author.srgb((206, 208, 204))
    luminance = np.array((.2126, .7152, .0722), np.float32)
    character = np.clip((rgb * luminance).sum(1) / np.maximum((ref * luminance).sum(1), .008), .18, 1.35)
    restored_blue = author.encoded(author.srgb(cfg['blue']) * character[:, None])
    rows = []
    for kind in ('albedo', 'normal', 'metallic'):
        file = folder / ('5AT_tender_' + kind + '.png'); image = Image.open(file)
        assert image.size == (4096, 4096) and image.mode == 'RGBA'
        before = np.array(image); after = before.copy(); before_sha = sha(file)
        if kind == 'albedo':
            after.reshape(-1, 4)[ids, :3] = restored_blue
            after[new_mask, :3] = cfg['stripe']
        elif kind == 'normal':
            after[old_mask] = (128, 128, 255, 255)
        else:
            after[old_mask] = (0, 255, 0, 168)
        assert np.array_equal(before[~old_mask], after[~old_mask])
        Image.fromarray(after).save(file, compress_level=6)
        rows.append(dict(kind=kind, path=str(file), before_sha256=before_sha, after_sha256=sha(file),
                         edited_pixels=int(np.any(before != after, axis=-1).sum()),
                         outside_old_stripe_exact=True, core_min=after[new_mask].min(0).tolist(),
                         core_max=after[new_mask].max(0).tolist()))
    Image.fromarray(new_mask.astype('u1') * 255).save(evidence / 'tender72mm_band.png')
    Image.fromarray(old_mask.astype('u1') * 255).save(evidence / 'tender_removed145mm_band.png')
    report = dict(status='tender72mm_maps_repaired_requires_native_render', width_m=.072, centre_world_y=2.110,
                  old_band_pixels=int(old_mask.sum()), white_band_pixels=int(new_mask.sum()),
                  outside_old_band_exact=True, textures=rows,
                  scope='Only White Line tender albedo/normal/metallic; no other theme or cab-interior map change.')
    (evidence / 'tender-stripe-repair.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    a = parser.parse_args(); assert not a.out.exists(), 'Refuse to overwrite an existing stage'
    hashes = {f.relative_to(a.source): sha(f) for f in a.source.rglob('*') if f.is_file()}
    a.out.mkdir(parents=True); package = a.out / a.source.name; shutil.copytree(a.source, package)
    evidence = a.out / 'stripe_evidence'; result = repair_folder(package / 'ConceptWhiteLine_engine', evidence)
    result['tender'] = repair_tender_folder(package / 'ConceptWhiteLine_tender', evidence / 'tender')
    expected = {Path('ConceptWhiteLine_' + atlas + '/5AT_' + atlas + '_' + kind + '.png')
                for atlas in ('engine', 'tender') for kind in ('albedo', 'normal', 'metallic')}
    changed = {rel for rel, h in hashes.items() if sha(package / rel) != h}
    assert changed == expected, ('Unexpected package changes', changed)
    assert all(sha(a.source / rel) == h for rel, h in hashes.items())
    pngs = list(package.rglob('*.png')); assert len(pngs) == 18
    assert all(Image.open(f).size == (4096, 4096) and Image.open(f).mode == 'RGBA' for f in pngs)
    result.update(package=str(package), source=str(a.source), changed_files=sorted(str(p) for p in changed),
                  all_other_package_files_exact=True, source_pack_unchanged=True, all18_pngs_present=True,
                  scope='Only White Line engine/tender albedo/normal/metallic PNGs. Royal, cab interiors, main bundle, AO and runtime unchanged.',
                  source_hashes={str(k): v for k, v in hashes.items()})
    (a.out / 'stripe-receipt.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('status', 'package', 'changed_files', 'wordmark_protected_pixels')}), flush=True)


if __name__ == '__main__':
    main()
