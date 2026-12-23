"""Fresh pigment-matched concept pack with native72mm lining in both themes.

Re-author pigment layers using the existing maintained4K per-texel paint
character, then invoke the canonical bounded front/lining/wordmark recipes.
Untouched PBR/cab maps and all unrelated package files are guarded exact.
"""
from pathlib import Path
import argparse, copy, hashlib, importlib.util, json, shutil, sys
import numpy as np
from PIL import Image, ImageFilter

R = Path(__file__).resolve().parents[2]
WORK = R / 'skins/Projects/5AT_Artwork_Concept_Liveries_4K_Work'
sys.path[:0] = [str(WORK), str(R / 'tools/asset_reader')]
import UnityPy

MAIN_SHA = '5cfa2b91d296584026e0ba5782deabcd730e7c8f43d187a1cf351b87fd64a666'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def native_palette(main):
    assert sha(main / 'ccl_bundle') == MAIN_SHA
    env = UnityPy.load(str(main / 'ccl_bundle')); objects = {x.path_id: x for x in env.objects}
    native = np.asarray(objects[1784883693093681170].read().image.convert('RGBA'))
    png = np.asarray(Image.open(main / 'BuiltinPaints/DVRT_New_engine/5AT_engine_albedo.png').convert('RGBA'))
    values = {}
    for name in ('blue', 'yellow'):
        mask = np.asarray(Image.open(R / 'build_out/artwork124_front_textures/texture_evidence' /
                                     ('mask_' + name + '_2048.png')).filter(ImageFilter.MinFilter(7))) > 0
        a, b = np.median(native[mask], 0).tolist(), np.median(png[mask], 0).tolist()
        assert a == b
        values[name] = tuple(int(v) for v in a[:3])
    assert values == dict(blue=(19, 42, 86), yellow=(213, 151, 15))
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--main', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); assert not args.out.exists(), 'Refuse to overwrite an existing stage'
    pigments = native_palette(args.main)
    import author_artwork_liveries as author
    import rehabilitate_front as finish
    for cfg in author.SCHEMES.values():
        assert cfg['blue'] == pigments['blue'] and cfg['yellow'] == pigments['yellow']
        assert cfg['stripe_width'] == .072
    source_hashes = {p.relative_to(args.source): sha(p) for p in args.source.rglob('*') if p.is_file()}
    args.out.mkdir(parents=True); package = args.out / args.source.name; shutil.copytree(args.source, package)
    draft = args.out / 'palette_drafts'; draft.mkdir(); author.PACK = draft
    master = author.logo_bitmap(); master_hash = hashlib.sha256(master.tobytes()).hexdigest()
    authored = {}
    for atlas in ('engine', 'tender'):
        with np.load(author.GB / (atlas + '_sem.npz')) as z:
            data = {k: z[k] for k in ('idx', 'P', 'N', 'mid', 'cls')}
        assert np.isfinite(data['P']).all() and np.isfinite(data['N']).all()
        for skin in author.SCHEMES:
            print('Re-author pigment with retained source character', skin, atlas, flush=True)
            authored[skin + '_' + atlas] = author.scheme_atlas(skin, atlas, data, author.BASE / ('WardaleService_' + atlas), master)
            name = '5AT_' + atlas + '_albedo.png'
            shutil.copyfile(draft / (skin + '_' + atlas) / name, package / (skin + '_' + atlas) / name)
        del data
    finish.WORK = args.out / 'recipe_evidence'; finish.WORK.mkdir()
    finished = {}
    for skin, cfg in author.SCHEMES.items():
        print('Fit physical lining and retained lettering', skin, flush=True)
        finished[skin] = finish.apply_front(package / (skin + '_engine'), cfg['yellow'])
    # Change only the matching paint-can swatches; theme identity and all
    # unrelated settings remain exactly equal as structured data.
    config = package / 'theme_config.json'; before_cfg = json.loads(config.read_text())
    after_cfg = copy.deepcopy(before_cfg)
    hex_colour = lambda c: '#' + ''.join(f'{v:02X}' for v in c)
    expected_names = {x['name'] for x in author.SCHEMES.values()}
    assert {x['Name'] for x in after_cfg['Themes']} == expected_names
    for row in after_cfg['Themes']:
        row['LabelBaseColor'] = hex_colour(pigments['blue'])
        row['LabelAccentColorB'] = hex_colour(pigments['yellow'])
    config.write_text(json.dumps(after_cfg, indent=2) + '\n')
    compare_cfg = copy.deepcopy(after_cfg)
    for old, new in zip(before_cfg['Themes'], compare_cfg['Themes']):
        new['LabelBaseColor'] = old['LabelBaseColor']; new['LabelAccentColorB'] = old['LabelAccentColorB']
    assert compare_cfg == before_cfg
    assert master_hash == hashlib.sha256(author.logo_bitmap().tobytes()).hexdigest()
    old_aa = json.loads((R / 'build_out/artwork126_wordmark_aa_v2/wordmark-receipt.json').read_text())
    new_aa = finished['ConceptWhiteLine']['white_wordmark126']
    sampling_keys = ('master_size', 'samples_per_axis', 'samples_per_texel', 'linear_light_area_integration',
                     'position_m', 'height_m', 'outline_master_pixels', 'patch_regions')
    assert all(old_aa[k] == new_aa[k] for k in sampling_keys), 'White AA geometry or sampling changed'
    changed = {rel for rel, h in source_hashes.items() if sha(package / rel) != h}
    expected_textures = {Path(skin + '_' + atlas) / ('5AT_' + atlas + '_albedo.png')
                         for skin in author.SCHEMES for atlas in ('engine', 'tender')}
    expected_textures |= {Path('ConceptRoyalBlue_' + atlas) / ('5AT_' + atlas + '_' + kind + '.png')
                          for atlas in ('engine', 'tender') for kind in ('normal', 'metallic')}
    assert changed == expected_textures | {Path('theme_config.json')}, changed
    assert all(sha(args.source / rel) == h for rel, h in source_hashes.items())
    textures = list(package.rglob('*.png')); assert len(textures) == 18
    assert all(Image.open(p).size == (4096, 4096) and Image.open(p).mode == 'RGBA' for p in textures)
    assert sha(args.main / 'ccl_bundle') == MAIN_SHA
    report = dict(status='pigment_and_lining_stage_requires_actual_native_review', source=str(args.source), package=str(package),
                  main_reference=str(args.main), main_reference_sha256=MAIN_SHA, native_and_external_pigments=pilot_json(pigments),
                  source_character_reauthored_not_flat_bucket_fill=True, master_shape_exact=True,
                  white_AA_geometry_and_sampling_parameters_exact=True, royal_white_wordmark_kept=True,
                  changed_files=sorted(str(p) for p in changed), changed_texture_files=len(expected_textures),
                  other_texture_files_exact=len(textures) - len(expected_textures), all_cab_interiors_exact=True,
                  white_normal_and_metal_maps_exact=True, source_pack_unchanged=True, main_bundle_unchanged=True,
                  no_new_UV_AO_shader_runtime_dependency=True, maps_native4096_RGBA=True,
                  theme_swatches_only_metadata_changes=True, schemes=author.SCHEMES,
                  authored=authored, finished=finished, source_hashes={str(k): v for k, v in source_hashes.items()},
                  limits=['Pigments match builtin DVRT New; retained4K gloss/detail can still change perceived colour under lighting',
                          'No live radio/lifecycle/save/weather/VR/performance acceptance inferred'])
    (args.out / 'palette-lining-receipt.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('status', 'package', 'changed_texture_files', 'other_texture_files_exact')}), flush=True)


def pilot_json(values):
    return {k: list(v) for k, v in values.items()}


if __name__ == '__main__':
    main()
