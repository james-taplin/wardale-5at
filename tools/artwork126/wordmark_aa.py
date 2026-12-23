"""Area-antialias the existing White Line5AT wordmark at native4K density.

Uses the original high-resolution master, position, colour and outline. Four
separate native UV-chart instances get their own measured UV/world affine
derivatives. Linear-light area integration replaces single-point coverage.
No texture enlargement, font blur, normal/metal edit, UV or model change.
"""
from pathlib import Path
import argparse, hashlib, json, shutil, sys
import numpy as np
from PIL import Image, ImageFilter

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'tools/artwork125'))
from white_stripe import author_module, semantics
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def components(points, radius=12):
    parent = np.arange(len(points)); buckets = {}
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return int(i)
    for i, (x, y) in enumerate(points):
        bx, by = int(x) // radius, int(y) // radius
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in buckets.get((bx + dx, by + dy), ()):
                    if ((points[j] - points[i]) ** 2).sum() <= radius * radius:
                        a, b = root(i), root(j)
                        if a != b:
                            parent[max(a, b)] = min(a, b)
        buckets.setdefault((bx, by), []).append(i)
    return np.array([root(i) for i in range(len(points))])


def repair_engine(folder, evidence, samples=16):
    folder, evidence = Path(folder), Path(evidence); evidence.mkdir(parents=True, exist_ok=True)
    assert folder.name == 'ConceptWhiteLine_engine'
    a = author_module(); sem = semantics(a); cfg = a.SCHEMES['ConceptWhiteLine']
    idx, p, n, cls, fair = [sem[k] for k in ('idx', 'P', 'N', 'cls', 'fair')]
    world = p.copy(); world[fair] = a.fairing_sweep(world[fair]); master = a.logo_bitmap()
    stroke_master = master.filter(ImageFilter.MaxFilter(35))
    file = folder / '5AT_engine_albedo.png'; image = Image.open(file)
    assert image.mode == 'RGBA' and image.size == (4096, 4096)
    before = np.array(image); after = before.copy(); flat = after.reshape(-1, 4)
    base_file = a.BASE / 'WardaleService_engine/5AT_engine_albedo.png'
    base = np.asarray(Image.open(base_file).convert('RGBA')).reshape(-1, 4)
    edited = np.zeros(4096 * 4096, bool); rows = []
    for side in (-1, 1):
        old_cover = a.logo_coverage(master, world, n, (0, 1.615, 5.12), .235, side, stroke=17)
        ii = np.where(old_cover > .0001)[0]; pixels = idx[ii]
        positions = np.c_[pixels % 4096, pixels // 4096]
        labels = components(positions)
        assert len(np.unique(labels)) == 2, 'Expected outer and inner chart for this side'
        for label in np.unique(labels):
            member = labels == label; lo = positions[member].min(0) - 2; hi = positions[member].max(0) + 2
            xmean = float(p[ii[member], 0].mean())
            local = ((idx % 4096 >= lo[0]) & (idx % 4096 <= hi[0]) &
                     (idx // 4096 >= lo[1]) & (idx // 4096 <= hi[1]) &
                     (abs(p[:, 0] - xmean) < .0002) & (n[:, 0] * side > .65))
            chosen = np.where(local)[0]; ids = idx[chosen]
            q = np.c_[ids % 4096 + .5, ids // 4096 + .5, np.ones(len(ids))]
            coef = np.linalg.lstsq(q, p[chosen], rcond=None)[0]
            error = abs(q @ coef - p[chosen]); assert error.max() < .0002, ('Mixed or nonplanar UV chart', side, error.max())
            fill = np.zeros(len(ids), 'f8'); stroke = np.zeros(len(ids), 'f8')
            for oy in (np.arange(samples) + .5) / samples - .5:
                for ox in (np.arange(samples) + .5) / samples - .5:
                    sub = q.copy(); sub[:, 0] += ox; sub[:, 1] += oy
                    pp = sub @ coef; pp = a.fairing_sweep(pp)
                    fill += a.logo_coverage(master, pp, n[chosen], (0, 1.615, 5.12), .235, side)
                    stroke += a.logo_coverage(stroke_master, pp, n[chosen], (0, 1.615, 5.12), .235, side)
            fill /= samples * samples; stroke /= samples * samples
            assert np.all(stroke + 1e-6 >= fill)
            rgb = a.srgb(base[ids, :3]); ref = np.tile(a.srgb((30, 57, 118)), (len(ids), 1))
            cc = cls[chosen]; ref[cc == 10] = a.srgb((236, 152, 26)); ref[cc == 12] = a.srgb((206, 208, 204))
            weights = np.array((.2126, .7152, .0722), 'f4')
            character = np.clip((rgb * weights).sum(1) / np.maximum((ref * weights).sum(1), .008), .18, 1.35)
            blue = a.srgb(cfg['blue']) * character[:, None]
            # Nested coverage is integrated as disjoint paint areas, avoiding
            # an artificial blue fringe from sequential averaged-alpha blends.
            mixed = (blue * (1 - stroke[:, None]) + a.srgb((173, 27, 32)) * (stroke - fill)[:, None] +
                     a.srgb(cfg['yellow']) * fill[:, None])
            flat[ids, :3] = a.encoded(mixed); edited[ids] = True
            crop = (int(lo[0]), int(lo[1]), int(hi[0] + 1), int(hi[1] + 1))
            key = ('left' if side < 0 else 'right') + ('_outer' if xmean * side > 0 else '_inner')
            Image.fromarray(before).crop(crop).save(evidence / (key + '_before_native_pixels.png'))
            Image.fromarray(after).crop(crop).save(evidence / (key + '_areaAA_native_pixels.png'))
            rows.append(dict(side=side, surface=key, original_bbox_min=(lo + 2).tolist(), original_bbox_max=(hi - 2).tolist(),
                             original_pixel_width=int(hi[0] - lo[0] - 3), original_pixel_height=int(hi[1] - lo[1] - 3),
                             local_samples=len(ids), plane_max_error_m=float(error.max()),
                             plane_rms_error_m=float(np.sqrt((error ** 2).mean())),
                             world_derivatives_per_pixel=coef[:2].tolist(),
                             area_edge_pixels=int(((stroke > 0) & (stroke < 1)).sum())))
    assert np.array_equal(before.reshape(-1, 4)[~edited], flat[~edited])
    before_sha = sha(file); Image.fromarray(after).save(file, compress_level=6)
    report = dict(status='native4K_wordmark_areaAA_requires_matched_Unity_review', master_size=list(master.size),
                  samples_per_axis=samples, samples_per_texel=samples * samples, linear_light_area_integration=True,
                  position_m=[0, 1.615, 5.12], height_m=.235, outline_master_pixels=17,
                  yellow_srgb=list(cfg['yellow']), red_srgb=[173, 27, 32],
                  before_sha256=before_sha, after_sha256=sha(file),
                  modified_pixels=int(np.any(before != after, axis=-1).sum()), patch_regions=rows,
                  outside_local_wordmark_regions_exact=True, source_base_albedo_sha256=sha(base_file),
                  no_upscaling_blur_model_UV_normal_metal_AO_runtime_change=True,
                  limitation='Native glyph height is about48texels; coverage AA smooths edges but cannot add actual atlas density.')
    (evidence / 'wordmark-aa.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True); parser.add_argument('--out', type=Path, required=True)
    a = parser.parse_args(); assert not a.out.exists()
    hashes = {f.relative_to(a.source): sha(f) for f in a.source.rglob('*') if f.is_file()}
    a.out.mkdir(parents=True); package = a.out / a.source.name; shutil.copytree(a.source, package)
    report = repair_engine(package / 'ConceptWhiteLine_engine', a.out / 'wordmark_evidence')
    changed = {rel for rel, h in hashes.items() if sha(package / rel) != h}
    assert changed == {Path('ConceptWhiteLine_engine/5AT_engine_albedo.png')}
    assert all(sha(a.source / rel) == h for rel, h in hashes.items())
    report.update(package=str(package), source=str(a.source), changed_files=[str(x) for x in changed],
                  other17_pngs_and_metadata_exact=True, source_pack_unchanged=True)
    (a.out / 'wordmark-receipt.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(status=report['status'], package=str(package), modified_pixels=report['modified_pixels'])), flush=True)


if __name__ == '__main__':
    main()
