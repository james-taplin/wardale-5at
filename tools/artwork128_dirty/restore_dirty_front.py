"""Restore the original DVRT dirty front finish inside its two existing charts.

Fresh stage only. Native BC7 texture streams and matching dirty-engine PNGs are
the only outputs changed. Original114 weathering is retained, not synthesized.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import sys
import zlib

import numpy as np
from PIL import Image

R = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(R / 'tools/artwork124'), str(R / 'tools/asset_reader')]
import front_textures as prior
import UnityPy
from UnityPy.streams import EndianBinaryReader

SOURCE = R / 'build_out/artwork127_tender_only_charging/Wardale 5AT'
SOURCE_SHA = '5cfa2b91d296584026e0ba5782deabcd730e7c8f43d187a1cf351b87fd64a666'
ORIGINAL = prior.BASELINE
ORIGINAL_SHA = prior.BASELINE_SHA
SKIN = 'DVRT_engine'
KINDS = ('albedo', 'metallic')
sha = lambda data: hashlib.sha256(data).hexdigest()


def padded_original(current, original, cores, masks):
    """Exact source core; nearest own-core pixels in the four-pixel margin.

    The margin must not restore adjacent original atlas islands, which could
    bleed through bilinear/mip filtering on the remodeled front. Sorted integer
    distances give deterministic nearest-core extension without a dependency.
    """
    result = np.asarray(current.convert('RGBA')).copy()
    source = np.asarray(original.convert('RGBA'))
    original_result = result.copy()
    for chart, core_full in cores.items():
        selected = masks[chart]
        yy, xx = np.where(selected)
        box = (slice(yy.min(), yy.max() + 1), slice(xx.min(), xx.max() + 1))
        core = core_full[box]
        active = selected[box]
        values = source[box]
        filled = core.copy()
        patch = result[box]
        patch[core] = values[core]
        h, w = core.shape
        offsets = sorted((dx * dx + dy * dy, dy, dx)
                         for dy in range(-4, 5) for dx in range(-4, 5))
        for _, dy, dx in offsets:
            ys = slice(max(0, -dy), min(h, h - dy))
            xs = slice(max(0, -dx), min(w, w - dx))
            yd = slice(max(0, dy), min(h, h + dy))
            xd = slice(max(0, dx), min(w, w + dx))
            take = active[yd, xd] & ~filled[yd, xd] & core[ys, xs]
            patch[yd, xd][take] = values[ys, xs][take]
            filled[yd, xd] |= take
        assert np.all(filled[active]), ('Unfilled padding', chart)
        assert np.array_equal(result[core_full], source[core_full])
    active = np.logical_or.reduce(list(masks.values()))
    assert np.array_equal(result[~active], original_result[~active])
    return Image.fromarray(result)


def block_audit(before, after, active):
    rows = []
    offset = 0
    size = 2048
    for level in range(12):
        bw = max(1, (size + 3) // 4)
        length = bw * bw * 16
        old = np.frombuffer(before, 'u1', length, offset).reshape(-1, 16)
        new = np.frombuffer(after, 'u1', length, offset).reshape(-1, 16)
        a = np.pad(np.flipud(active), ((0, bw * 4 - size),
                                      (0, bw * 4 - size)), mode='edge')
        allowed = a.reshape(bw, 4, bw, 4).any((1, 3)).ravel()
        changed = np.any(old != new, axis=1)
        assert not np.any(changed & ~allowed), ('Outside blocks changed', level)
        rows.append(dict(mip=level, size=size, allowed_blocks=int(allowed.sum()),
                         actual_changed_blocks=int(changed.sum()),
                         outside_allowed_blocks_byte_exact=True))
        offset += length
        if size > 1:
            active = active.reshape(size // 2, 2, size // 2, 2).any((1, 3))
            size //= 2
    assert offset == len(before) == len(after)
    return rows


def core_stats(image, cores):
    a = np.asarray(image.convert('RGBA'))
    return {name: dict(pixels=int(core.sum()),
                       rgba_percentiles_0_10_50_90_100=np.percentile(
                           a[core], [0, 10, 50, 90, 100], axis=0).tolist())
            for name, core in cores.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=R / 'build_out/artwork128_dvrt_dirty_front')
    args = parser.parse_args()
    out = args.out
    assert not out.exists(), 'Refuse to overwrite an existing stage'
    assert sha((SOURCE / 'ccl_bundle').read_bytes()) == SOURCE_SHA
    assert sha((ORIGINAL / 'ccl_bundle').read_bytes()) == ORIGINAL_SHA
    out.mkdir(parents=True)
    evidence = out / 'texture_evidence'
    evidence.mkdir()
    masks, mask_report = prior.masks(2048, evidence)
    uv, tri, labels = prior.donor_groups()
    cores = {name: prior.raster(uv, tri[labels[tri[:, 0]] == group], 2048)
             for name, group in prior.GROUPS.items()}
    active = np.logical_or.reduce(list(masks.values()))
    protected = np.asarray(Image.open(evidence / 'protected_2048.png')) > 0
    # Preserve whole base-level blocks shared with unrelated surface charts.
    # These touch only96 margin pixels, none of either actual donor core.
    protected_blocks = protected.reshape(512, 4, 512, 4).any((1, 3))
    blocked = protected_blocks.repeat(4, 0).repeat(4, 1)
    assert all(not (core & blocked).any() for core in cores.values())
    native_active = active & ~blocked
    excluded_padding_pixels = int((active & blocked).sum())
    blocks = native_active.reshape(512, 4, 512, 4).any((1, 3))
    touched = blocks.repeat(4, 0).repeat(4, 1)
    protected_block_overlap = int((touched & protected).sum())
    assert protected_block_overlap == 0
    for name, core in cores.items():
        Image.fromarray(core.astype('u1') * 255).save(evidence / ('core_' + name + '.png'))
    source_hashes = {p.relative_to(SOURCE): sha(p.read_bytes())
                     for p in SOURCE.rglob('*') if p.is_file()}
    env = UnityPy.load(str(SOURCE / 'ccl_bundle'))
    objects = {o.path_id: o for o in env.objects}
    original_env = UnityPy.load(str(ORIGINAL / 'ccl_bundle'))
    originals = {o.path_id: o for o in original_env.objects}
    normal_id = prior.MAPS[SKIN]['normal']
    for package_root, atlas in ((SOURCE, objects), (ORIGINAL, originals)):
        normal = np.asarray(atlas[normal_id].read().image.convert('RGBA'))
        assert np.all(normal[active] == (254, 128, 128, 128))
        normal_png = np.asarray(Image.open(package_root / 'BuiltinPaints' / SKIN /
                                          '5AT_engine_normal.png').convert('RGBA'))
        assert np.all(normal_png[active] == (128, 128, 255, 255))
    raw_objects = {i: sha(o.get_raw_data()) for i, o in objects.items()}
    bundle = next(iter(env.files.values()))
    resources = {}
    intervals = {}
    rows = []
    package = out / 'Wardale 5AT'
    shutil.copytree(SOURCE, package)
    for kind in KINDS:
        tid = prior.MAPS[SKIN][kind]
        tex = objects[tid].read()
        original = originals[tid].read()
        for key in ('m_Width', 'm_Height', 'm_TextureFormat', 'm_MipCount', 'm_ColorSpace'):
            assert getattr(tex, key) == getattr(original, key), (tid, key)
        native_image = padded_original(tex.image, original.image, cores, masks)
        before = tex.get_image_data()
        patched, _ = prior.compressed_patch(tex, native_image, native_active, before)
        audit = block_audit(before, patched, native_active)
        stream = tex.m_StreamData
        name = Path(stream.path.replace('archive:/', '')).name
        if name not in resources:
            resources[name] = [bundle.files[name].bytes,
                               bytearray(bundle.files[name].bytes)]
            intervals[name] = []
        start, end = stream.offset, stream.offset + stream.size
        assert resources[name][0][start:end] == before
        assert all(end <= a or start >= b for a, b in intervals[name])
        resources[name][1][start:end] = patched
        intervals[name].append((start, end))
        native_image.save(evidence / (kind + '_native_target.png'))
        tex.image.save(evidence / (kind + '_native_before.png'))
        rel = Path('BuiltinPaints') / SKIN / ('5AT_engine_' + kind + '.png')
        current_png = Image.open(SOURCE / rel)
        original_png = Image.open(ORIGINAL / rel)
        assert current_png.size == original_png.size == (2048, 2048)
        result_png = padded_original(current_png, original_png, cores, masks)
        result_png.save(package / rel, compress_level=6)
        current_rgba = np.asarray(current_png.convert('RGBA'))
        result_rgba = np.asarray(result_png)
        original_rgba = np.asarray(original_png.convert('RGBA'))
        assert np.array_equal(current_rgba[~active], result_rgba[~active])
        assert all(np.array_equal(result_rgba[c], original_rgba[c]) for c in cores.values())
        rows.append(dict(kind=kind, texture_id=tid, external_path=rel.as_posix(),
                         stream=name, offset=start, size=stream.size,
                         source_stream_sha256=sha(before), original114_stream_sha256=sha(original.get_image_data()),
                         candidate_stream_sha256=sha(patched),
                         source_png_sha256=source_hashes[rel], candidate_png_sha256=sha((package / rel).read_bytes()),
                         changed_png_pixels=int(np.any(current_rgba != result_rgba, axis=-1).sum()),
                         outside_padded_chart_png_pixels_exact=True,
                         png_core_matches_original114_exact=True,
                         before_native_stats=core_stats(tex.image, cores),
                         restored_original_native_stats=core_stats(original.image, cores),
                         mips=audit))
        print('Restored original114', SKIN, kind, flush=True)
    for name, (old, new) in resources.items():
        cursor = 0
        for start, end in sorted(intervals[name]):
            assert new[cursor:start] == old[cursor:start]
            cursor = end
        assert new[cursor:] == old[cursor:]
        reader = bundle.files[name]
        replacement = EndianBinaryReader(bytes(new), reader.endian)
        replacement.flags = reader.flags
        bundle.files[name] = replacement
    candidate = package / 'ccl_bundle'
    candidate.write_bytes(bundle.save(packer=(67, 65)))
    checked_env = UnityPy.load(str(candidate))
    checked = {o.path_id: o for o in checked_env.objects}
    assert set(checked) == set(objects)
    assert all(sha(checked[i].get_raw_data()) == h for i, h in raw_objects.items())
    changed_ids = {row['texture_id'] for row in rows}
    unrelated_textures = 0
    for tid, obj in objects.items():
        if obj.type.name == 'Texture2D' and tid not in changed_ids:
            assert obj.read().get_image_data() == checked[tid].read().get_image_data(), tid
            unrelated_textures += 1
    for row in rows:
        tex = checked[row['texture_id']].read()
        assert sha(tex.get_image_data()) == row['candidate_stream_sha256']
        before_image = np.asarray(objects[row['texture_id']].read().image.convert('RGBA'))
        after_image = np.asarray(tex.image.convert('RGBA'))
        assert np.array_equal(before_image[protected], after_image[protected])
        tex.image.save(evidence / (row['kind'] + '_native_reloaded.png'))
        row['reloaded_native_stats'] = core_stats(tex.image, cores)
    allowed_files = {Path('ccl_bundle')} | {Path(row['external_path']) for row in rows}
    for rel, digest in source_hashes.items():
        assert sha((SOURCE / rel).read_bytes()) == digest, ('Source was modified', rel)
        if rel not in allowed_files:
            assert sha((package / rel).read_bytes()) == digest, ('Unrelated package file changed', rel)
    crc = 0
    for item in next(iter(checked_env.files.values())).files.values():
        crc = zlib.crc32(item.reader.bytes if hasattr(item, 'reader') else item.bytes, crc)
    report = dict(status='dirty_DVRT_texture_only_stage_requires_native_visual_review',
                  source=str(SOURCE), source_sha256=SOURCE_SHA,
                  original=str(ORIGINAL), original_sha256=ORIGINAL_SHA,
                  candidate=str(candidate), sha256=sha(candidate.read_bytes()), crc=crc,
                  target_skin=SKIN, changed_texture_stream_ids=sorted(changed_ids),
                  all_serialized_objects_byte_exact=True,
                  unrelated_texture_streams_byte_exact=unrelated_textures,
                  all_non_target_package_files_byte_exact=True,
                  original_source_packages_unchanged=True,
                  DVRT_normal_native_and_png_byte_exact=True,
                  DVRT_New_all_maps_byte_exact=True, all_AO_exact=True,
                  no_geometry_UV_material_shader_runtime_or_4K_changes=True,
                  cause='Checkpoint124 replaced original dirty donor charts with RGB49/48/44 and fixed metallic/smoothness',
                  recipe='Original114 core pixels exactly restored; nearest own-core pixels extend into existing4px padding',
                  normals='Original114 and127 front donor normal charts are already flat; no new normal data authored',
                  protected_surface_pixels_in_touched_BC7_blocks=protected_block_overlap,
                  shared_native_base_blocks_retained_padding_pixels=excluded_padding_pixels,
                  native_base_protected_surface_pixels_exact=True,
                  masks=mask_report, textures=rows,
                  resources=[dict(name=name, source_sha256=sha(old), candidate_sha256=sha(new),
                                  allowed_intervals=sorted(intervals[name]))
                             for name, (old, new) in resources.items()],
                  limitations=['Actual native visual approval is pending',
                               'Whole4x4 BC7 blocks are the native edit unit',
                               'Small mip tails necessarily combine atlas neighbours',
                               'Weathering retains original small donor chart resolution; no new UV density'])
    (out / 'texture-receipt.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('candidate', 'sha256', 'crc', 'status')}), flush=True)


if __name__ == '__main__':
    main()
