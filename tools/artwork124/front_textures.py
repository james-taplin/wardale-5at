"""Localized donor-chart finish, with original114 albedo restoration.

Texture data only. No serialized Unity object, shader, AO, material or runtime
code is modified. The native compressed stream edits retain existing offsets,
formats, colour-space flags and mip counts. The CLI never overwrites a stage.
"""
from pathlib import Path
import argparse, hashlib, importlib.util, json, shutil, sys, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

R = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(R / 'tools/asset_reader'), str(R / 'tools/uv2')]
import UnityPy
from uv2lib import _Reader
from UnityPy.export.Texture2DConverter import image_to_texture2d
from UnityPy.streams import EndianBinaryReader

BASELINE = R / 'build_out/artwork114_front_fittings/Wardale 5AT'
BASELINE_SHA = '24a22046c03d1a8a2c9f07819c9f1f50af57ef200c7d6dde296f50f952c4511e'
MAPS = {
    'DVRT_engine': {'albedo': -5797980997589294066,
                    'normal': 3738849365813055427, 'metallic': 1741978449426866352},
    'DVRT_New_engine': {'albedo': 1784883693093681170,
                        'normal': 7775037534243476588, 'metallic': -1118482231737532194},
}
PALETTES = {
    'DVRT_engine': {'yellow': (49, 48, 44), 'blue': (49, 48, 44),
                    'yellow_metallic': (0, 255, 0, 53), 'blue_metallic': (0, 255, 0, 59)},
    'DVRT_New_engine': {'yellow': (213, 151, 15), 'blue': (19, 42, 86),
                        'yellow_metallic': (0, 255, 0, 91), 'blue_metallic': (0, 255, 0, 105)},
}
GROUPS = {'yellow': 8938, 'blue': 8800}
sha = lambda b: hashlib.sha256(b).hexdigest()


def linear(a):
    return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)


def srgb(a):
    return np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 0) ** (1 / 2.4) - .055)


def read_rows():
    r = _Reader((R / 'reference/cp114_front/paint-kit.bin').read_bytes())
    assert r.string() == '5ATPAINT114'
    rows = []
    for _ in range(r.i32()):
        name, atlas, count = r.string(), r.string(), r.i32()
        data = r.arr('<f4', count * 8).reshape(count, 8)
        faces = r.arr('<i4', r.i32()).reshape(-1, 3)
        rows.append(dict(name=name, atlas=atlas, uv=data[:, 6:8], tri=faces))
    assert r.o == len(r.d)
    return rows


def donor_groups():
    d = np.load(R / 'reference/cp112_part2/fairing-donor.npz')
    tri = d['triangles']; parent = np.arange(len(d['vertices']))
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return int(i)
    for a, b, c in tri:
        for x, y in ((a, b), (b, c)):
            x, y = root(x), root(y)
            if x != y:
                parent[max(x, y)] = min(x, y)
    labels = np.array([root(i) for i in range(len(parent))])
    return d['uv0'][:, :2], tri, labels


def raster(uv, tri, size):
    """Pixel-centre coverage, so adjacent charts do not overlap by draw rounding."""
    out = np.zeros((size, size), dtype=bool)
    xy = uv.astype('f8') * size; xy[:, 1] = size - xy[:, 1]
    assert np.isfinite(xy).all()
    for f in tri:
        q = xy[f]; m = np.stack([q[1] - q[0], q[2] - q[0]], axis=1)
        if abs(np.linalg.det(m)) < 1e-10:
            continue
        lo = np.maximum(np.floor(q.min(0) - .5).astype(int), 0)
        hi = np.minimum(np.ceil(q.max(0) + .5).astype(int), size)
        if (hi <= lo).any():
            continue
        xx, yy = np.meshgrid(np.arange(lo[0], hi[0]) + .5,
                             np.arange(lo[1], hi[1]) + .5)
        ab = np.stack([xx - q[0, 0], yy - q[0, 1]], -1) @ np.linalg.inv(m).T
        hit = (ab[..., 0] >= -1e-9) & (ab[..., 1] >= -1e-9) & (ab.sum(-1) <= 1 + 1e-9)
        out[lo[1]:hi[1], lo[0]:hi[0]] |= hit
    return out


def masks(size, folder):
    assert size in (2048, 4096)
    uv, tri, labels = donor_groups()
    selected = np.isin(labels[tri[:, 0]], list(GROUPS.values()))
    protected = raster(uv, tri[~selected], size)
    # The kit includes the legacy fairing and the replacement shell. The
    # donor above supplies the legacy fairing's non-target charts explicitly;
    # the replacement shell is remapped by the independent geometry stage.
    protected_rows = 0
    for row in read_rows():
        if row['atlas'] != 'engine' or '/fairing_valance/' in row['name'] or 'Artwork106_front_shell_LOD0' in row['name']:
            continue
        protected |= raster(row['uv'], row['tri'], size); protected_rows += 1
    padding = size // 512
    result = {}; report = {}
    for name, group in GROUPS.items():
        faces = tri[labels[tri[:, 0]] == group]
        core = raster(uv, faces, size)
        overlap = core & protected
        assert not overlap.any(), (name, 'donor chart conflicts with real non-front geometry', int(overlap.sum()))
        grown = np.asarray(Image.fromarray(core).filter(ImageFilter.MaxFilter(2 * padding + 1)))
        active = grown & ~protected
        result[name] = active
        Image.fromarray(active.astype('u1') * 255).save(folder / ('mask_' + name + '_' + str(size) + '.png'))
        report[name] = dict(group=group, triangles=len(faces), core_pixels=int(core.sum()),
                            padding_pixels=padding, padded_pixels=int(active.sum()),
                            excluded_padding_pixels=int((grown & protected).sum()),
                            protected_core_overlap_pixels=int(overlap.sum()),
                            uv_min=uv[labels == group].min(0).tolist(), uv_max=uv[labels == group].max(0).tolist())
    assert not (result['yellow'] & result['blue']).any()
    Image.fromarray(protected.astype('u1') * 255).save(folder / ('protected_' + str(size) + '.png'))
    report['protected_rows'] = protected_rows
    return result, report


def finished(image, mask, skin, kind, native):
    a = np.array(image.convert('RGBA'))
    for chart, selected in mask.items():
        if kind == 'albedo':
            a[selected, :3] = PALETTES[skin][chart]
        elif kind == 'metallic':
            a[selected] = PALETTES[skin][chart + '_metallic']
        elif kind == 'normal':
            # Unity's native packed normal convention differs from the
            # ordinary tangent-space PNG imported by Skin Manager.
            a[selected] = (254, 128, 128, 128) if native else (128, 128, 255, 255)
        else:
            raise ValueError(kind)
    return Image.fromarray(a)


def compressed_patch(tex, image, active, baseline_bytes):
    assert tex.m_Width == tex.m_Height == 2048
    assert tex.m_TextureFormat == 25 and tex.m_MipCount == 12
    assert len(tex.get_image_data()) == len(baseline_bytes)
    new = bytearray(baseline_bytes); offset = 0; rows = []
    a = np.asarray(image).astype('f4') / 255
    gamma = tex.m_ColorSpace == 1
    rgb = linear(a[:, :, :3]) if gamma else a[:, :, :3]
    alpha = a[:, :, 3]; size = tex.m_Width
    for level in range(tex.m_MipCount):
        values = srgb(rgb) if gamma else rgb
        rgba = np.round(np.clip(np.dstack([values, alpha]), 0, 1) * 255).astype('u1')
        encoded, fmt = image_to_texture2d(Image.fromarray(rgba), tex.m_TextureFormat)
        assert fmt == tex.m_TextureFormat
        bw = max(1, (size + 3) // 4); length = bw * bw * 16
        assert len(encoded) == length
        padded = np.pad(np.flipud(active), ((0, bw * 4 - size), (0, bw * 4 - size)), mode='edge')
        blocks = padded.reshape(bw, 4, bw, 4).any(axis=(1, 3)).ravel()
        dest = np.frombuffer(new, dtype='u1', count=length, offset=offset).reshape(-1, 16)
        src = np.frombuffer(encoded, dtype='u1').reshape(-1, 16)
        before = np.frombuffer(baseline_bytes, dtype='u1', count=length, offset=offset).reshape(-1, 16)
        dest[blocks] = src[blocks]
        assert np.array_equal(dest[~blocks], before[~blocks])
        rows.append(dict(mip=level, size=size, changed_blocks=int(blocks.sum()), total_blocks=len(blocks)))
        offset += length
        if size > 1:
            rgb = rgb.reshape(size // 2, 2, size // 2, 2, 3).mean((1, 3))
            alpha = alpha.reshape(size // 2, 2, size // 2, 2).mean((1, 3))
            active = active.reshape(size // 2, 2, size // 2, 2).any((1, 3)); size //= 2
    assert offset == len(new)
    return bytes(new), rows


def patch_concept_folder(folder, mask, cfg):
    """Update native4K chart pixels only; no resizing or source-pack writes."""
    reports = []
    active = mask['yellow'] | mask['blue']
    for kind in ('albedo', 'normal', 'metallic'):
        file = folder / ('5AT_engine_' + kind + '.png')
        image = Image.open(file); assert image.size == (4096, 4096) and image.mode == 'RGBA'
        before = np.array(image); after = before.copy(); values = {}
        for chart, selected in mask.items():
            if kind == 'albedo':
                value = list(cfg[chart]); after[selected, :3] = value
            elif kind == 'normal':
                value = [128, 128, 255, 255]; after[selected] = value
            else:
                # Keep this maintained4K finish's actual native PBR response,
                # removing large baked streaks without importing another
                # palette's gloss. Median is measured before either edit.
                core = np.asarray(Image.fromarray(selected).filter(ImageFilter.MinFilter(9)))
                assert core.any()
                value = np.round(np.median(before[core], axis=0)).astype('u1').tolist()
                after[selected] = value
            values[chart] = value
        assert np.array_equal(before[~active], after[~active])
        Image.fromarray(after).save(file, compress_level=6)
        reports.append(dict(kind=kind, file=str(file), sha256=sha(file.read_bytes()), values=values,
                            changed_pixels=int(np.any(after != before, axis=-1).sum()),
                            outside_chart_masks_exact=True, dimensions=[4096, 4096], mode=image.mode))
    return reports


def concept_stage(source, out):
    """Regenerate pre-rehabilitation engine drafts using existing author recipe."""
    assert not out.exists(), 'Refuse to overwrite an existing concept stage'
    out.mkdir(parents=True); evidence = out / 'texture_evidence'; evidence.mkdir()
    mask, mask_report = masks(4096, evidence)
    script = source.parents[1] / 'author_artwork_liveries.py'
    assert script.exists(), script
    spec = importlib.util.spec_from_file_location('artwork124_original_draft_recipe', script)
    author = importlib.util.module_from_spec(spec); spec.loader.exec_module(author)
    source_hashes = {str(f.relative_to(source)): sha(f.read_bytes()) for f in source.rglob('*') if f.is_file()}
    package = out / source.name; shutil.copytree(source, package)
    draft = out / 'original_drafts'; draft.mkdir(); author.PACK = draft
    with np.load(author.GB / 'engine_sem.npz') as cached:
        data = {k: cached[k] for k in ('idx', 'P', 'N', 'mid', 'cls')}
    assert np.isfinite(data['P']).all() and np.isfinite(data['N']).all()
    logo = author.logo_bitmap(); authored = {}; rows = []
    for skin, cfg in author.SCHEMES.items():
        print('Regenerating clean original draft', skin, flush=True)
        authored[skin] = author.scheme_atlas(skin, 'engine', data, author.BASE / 'WardaleService_engine', logo)
        clean = draft / (skin + '_engine') / '5AT_engine_albedo.png'
        shutil.copyfile(clean, package / (skin + '_engine') / clean.name)
        rows.extend(patch_concept_folder(package / (skin + '_engine'), mask, cfg))
    changed = {(Path(row['file']).relative_to(package)).as_posix() for row in rows}
    assert len(changed) == 6
    for rel, h in source_hashes.items():
        assert sha((source / rel).read_bytes()) == h, ('Original concept pack changed', rel)
        if rel.replace('\\', '/') not in changed:
            assert sha((package / rel).read_bytes()) == h, ('Unrelated concept file changed', rel)
    textures = list(package.rglob('*.png'))
    assert len(textures) == 18
    for f in textures:
        image = Image.open(f); assert image.size == (4096, 4096) and image.mode == 'RGBA'
    report = dict(status='fresh4K_chart_stage_requires_native_visual_and_repaint_review', source=str(source),
                  package=str(package), recipe=str(script), recipe_sha256=sha(script.read_bytes()),
                  original_draft_albedos_regenerated_without_broad_rehabilitation=True,
                  original_pack_unchanged=True, modified_texture_files=len(changed),
                  other_texture_files_byte_exact=len(textures) - len(changed), all_cab_and_tender_maps_exact=True,
                  no_resize_or_upscaling=True, no_geometry_shader_runtime_AO_change=True,
                  schemes=author.SCHEMES, masks=mask_report, authored_drafts=authored, textures=rows,
                  source_hashes=source_hashes,
                  limits=['The original maintained paint artwork remains outside these two charts',
                          'No native renderer, Skin Manager repaint or weather acceptance inferred'])
    (out / 'concept-texture-receipt.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('status', 'package', 'modified_texture_files', 'other_texture_files_byte_exact')}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, help='Package folder or its ccl_bundle')
    parser.add_argument('--out', type=Path, required=True, help='Fresh output stage')
    parser.add_argument('--masks-only', action='store_true')
    parser.add_argument('--concept-source', type=Path, help='Create only a fresh4K concept stage from this original pack')
    a = parser.parse_args()
    if a.concept_source:
        concept_stage(a.concept_source, a.out); return
    assert a.source, '--source or --concept-source is required'
    source = a.source.parent if a.source.is_file() else a.source
    assert not a.out.exists(), 'Refuse to overwrite an existing output'
    assert sha((BASELINE / 'ccl_bundle').read_bytes()) == BASELINE_SHA
    a.out.mkdir(parents=True); evidence = a.out / 'texture_evidence'; evidence.mkdir()
    mask, mask_report = masks(2048, evidence)
    (a.out / 'mask-receipt.json').write_text(json.dumps(mask_report, indent=2) + '\n')
    if a.masks_only:
        print(json.dumps(mask_report)); return
    env = UnityPy.load(str(source / 'ccl_bundle')); objects = {x.path_id: x for x in env.objects}
    old = {i: sha(x.get_raw_data()) for i, x in objects.items()}
    base_env = UnityPy.load(str(BASELINE / 'ccl_bundle')); bases = {x.path_id: x for x in base_env.objects}
    bundle = next(iter(env.files.values())); resource_original = {}; resource_new = {}; intervals = {}; rows = []
    package = a.out / 'Wardale 5AT'; shutil.copytree(source, package)
    active = mask['yellow'] | mask['blue']
    for skin, maps in MAPS.items():
        for kind, tid in maps.items():
            tex = objects[tid].read(); baseline = bases[tid].read()
            for key in ('m_Width', 'm_Height', 'm_TextureFormat', 'm_MipCount', 'm_ColorSpace'):
                assert getattr(tex, key) == getattr(baseline, key), (tid, key)
            basis = baseline if kind == 'albedo' else tex
            image = finished(basis.image, mask, skin, kind, True)
            patched, mip_rows = compressed_patch(tex, image, active, basis.get_image_data())
            stream = tex.m_StreamData; assert stream.path and stream.size == len(patched)
            name = Path(stream.path.replace('archive:/', '')).name
            if name not in resource_new:
                resource_original[name] = bundle.files[name].bytes
                resource_new[name] = bytearray(resource_original[name]); intervals[name] = []
            start, end = stream.offset, stream.offset + stream.size
            assert resource_original[name][start:end] == tex.get_image_data()
            assert all(end <= x or start >= y for x, y in intervals[name])
            resource_new[name][start:end] = patched; intervals[name].append((start, end))
            image.save(evidence / (skin + '_' + kind + '_native_target.png'))
            rel = Path('BuiltinPaints') / skin / ('5AT_engine_' + kind + '.png')
            ext_basis = BASELINE / rel if kind == 'albedo' else source / rel
            ext_image = Image.open(ext_basis); assert ext_image.size == (2048, 2048)
            ext = finished(ext_image, mask, skin, kind, False)
            ext.save(package / rel)
            ext_before = np.array(ext_image.convert('RGBA')); ext_after = np.array(ext)
            assert np.array_equal(ext_before[~active], ext_after[~active])
            rows.append(dict(skin=skin, kind=kind, texture_id=tid, stream=name, offset=start, size=stream.size,
                             source_stream_sha256=sha(tex.get_image_data()), baseline_stream_sha256=sha(baseline.get_image_data()),
                             basis='original114' if kind == 'albedo' else 'source', output_stream_sha256=sha(patched),
                             external_path=str(rel), external_original_mode=ext_image.mode, mips=mip_rows))
            print('Patched', skin, kind, tid, flush=True)
    for name, raw in resource_new.items():
        cursor = 0
        for start, end in sorted(intervals[name]):
            assert raw[cursor:start] == resource_original[name][cursor:start]; cursor = end
        assert raw[cursor:] == resource_original[name][cursor:]
        reader = bundle.files[name]; replacement = EndianBinaryReader(bytes(raw), reader.endian)
        replacement.flags = reader.flags; bundle.files[name] = replacement
    candidate = package / 'ccl_bundle'; candidate.write_bytes(bundle.save(packer=(67, 65)))
    check = UnityPy.load(str(candidate)); checked = {x.path_id: x for x in check.objects}
    assert set(checked) == set(objects)
    assert all(sha(checked[i].get_raw_data()) == h for i, h in old.items()), 'Serialized Unity objects changed'
    changed_texture_ids = {x['texture_id'] for x in rows}
    for tid, obj in objects.items():
        if obj.type.name == 'Texture2D' and tid not in changed_texture_ids:
            assert checked[tid].read().get_image_data() == obj.read().get_image_data(), ('Unrelated texture/AO changed', tid)
    for row in rows:
        t = checked[row['texture_id']].read()
        assert sha(t.get_image_data()) == row['output_stream_sha256']
        t.image.save(evidence / (row['skin'] + '_' + row['kind'] + '_native_reloaded.png'))
    allowed_files = {Path('ccl_bundle')} | {Path(x['external_path']) for x in rows}
    for f in source.rglob('*'):
        if f.is_file() and f.relative_to(source) not in allowed_files:
            assert f.read_bytes() == (package / f.relative_to(source)).read_bytes(), ('Unrelated package file changed', f)
    crc = 0
    for f in next(iter(check.files.values())).files.values():
        crc = zlib.crc32(f.reader.bytes if hasattr(f, 'reader') else f.bytes, crc)
    report = dict(status='texture_only_stage_requires_actual_native_visual_review', source=str(source),
                  source_sha256=sha((source / 'ccl_bundle').read_bytes()), palette_baseline=str(BASELINE),
                  palette_baseline_sha256=BASELINE_SHA, candidate=str(candidate), sha256=sha(candidate.read_bytes()),
                  crc=crc, all_serialized_objects_exact=True, unrelated_textures_and_AO_exact=True,
                  unrelated_package_files_exact=True, material_shader_runtime_code_exact=True,
                  palettes=PALETTES, masks=mask_report, textures=rows,
                  resources=[dict(name=name, source_sha256=sha(resource_original[name]), output_sha256=sha(bytes(raw)),
                                  intervals=sorted(intervals[name])) for name, raw in resource_new.items()],
                  limitations=['BC7 edits operate on whole 4x4 blocks; mip tails necessarily combine atlas neighbours',
                               'Static stream checks do not establish in-game repaint/weather/motion acceptance'])
    (a.out / 'texture-receipt.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('candidate', 'sha256', 'crc', 'status')}), flush=True)


if __name__ == '__main__':
    main()
