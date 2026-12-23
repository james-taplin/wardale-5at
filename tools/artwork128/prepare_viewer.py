"""Prepare only staged assets128 using an explicitly selected final bundle.

Unity must first export model.json/geometry.bin/native maps into assets128.
The export's bundle SHA must match --source (or FIVEAT_VIEWER_SOURCE). This
script refreshes exact paint copies and derived viewer MR maps, versions every
texture URL by its actual digest, and never edits the live127 viewer/assets.
"""
from pathlib import Path, PurePosixPath
import argparse, copy, hashlib, json, os, shutil
import numpy as np
from PIL import Image

R = Path(__file__).resolve().parents[2]
VIEWER = Path(r'B:\GitHub repo\ccl_5AT\reviews\5AT Interactive 3D Review')
DEFAULT_SKINS = R / 'build_out/artwork128_palette_lining/5AT_Artwork_Concept_Liveries_4K'
MAP_KEYS = ('albedo', 'normal', 'mr', 'ao')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def asset_path(folder, relative):
    value = PurePosixPath(str(relative).replace('\\', '/'))
    assert not value.is_absolute() and '..' not in value.parts and ':' not in str(value), ('Unsafe asset path', relative)
    path = (folder / Path(*value.parts)).resolve()
    assert folder in path.parents, ('Asset escaped staging directory', relative)
    return path


def live_snapshot():
    files = [VIEWER / 'index.html', VIEWER / 'viewer.js']
    if (VIEWER / 'assets').exists():
        files += [p for p in (VIEWER / 'assets').rglob('*') if p.is_file()]
    return {str(p): sha(p) for p in files if p.exists()}


def clean_descriptor(value):
    if not isinstance(value, dict) or not isinstance(value.get('file'), str) or not value['file'].strip():
        return None
    value = copy.deepcopy(value); value['file'] = value['file'].strip().replace('\\', '/')
    return value


def convert_mr(source, target):
    """Match the installed Skin Manager sRGB-red / linear-alpha contract."""
    image = np.asarray(Image.open(source).convert('RGBA'))
    metal = image[:, :, 0].astype('f4') / 255
    metal = np.where(metal <= .04045, metal / 12.92, ((metal + .055) / 1.055) ** 2.4)
    out = np.zeros(image.shape, 'u1')
    out[:, :, 1] = 255 - image[:, :, 3]  # Three roughness = 1 - native smoothness.
    out[:, :, 2] = np.rint(metal * 255).astype('u1')
    out[:, :, 3] = 255
    Image.fromarray(out).save(target, compress_level=6)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=os.environ.get('FIVEAT_VIEWER_SOURCE'),
                        help='Final CCL package folder or ccl_bundle; never inferred from an unfinished build')
    parser.add_argument('--assets', type=Path, default=os.environ.get('FIVEAT_VIEWER_ASSETS', str(VIEWER / 'assets128')))
    parser.add_argument('--skins', type=Path, default=os.environ.get('FIVEAT_VIEWER_SKINS', str(DEFAULT_SKINS)))
    args = parser.parse_args()
    if args.source is None:
        parser.error('Provide --source or FIVEAT_VIEWER_SOURCE after the final candidate is selected')
    source = Path(args.source).resolve()
    bundle = source if source.is_file() else source / 'ccl_bundle'
    package = bundle.parent; assets = Path(args.assets).resolve(); skins = Path(args.skins).resolve()
    assert bundle.is_file() and skins.is_dir()
    assert assets.parent == VIEWER.resolve() and assets.name.startswith('assets128'), 'Only staged assets128 targets are permitted'
    assert assets != (VIEWER / 'assets').resolve(), 'Live assets are protected'
    metadata = assets / 'model.json'; geometry = assets / 'geometry.bin'
    assert metadata.is_file() and geometry.is_file(), 'Export final native geometry into assets128 before preparing paints'
    data = json.loads(metadata.read_text(encoding='utf-8'))
    assert data.get('status', '').startswith('exported_staged_native') and not data.get('exception')
    source_sha = sha(bundle)
    assert data['bundleSHA256'].lower() == source_sha, ('Stale or different native export', data['bundleSHA256'], source_sha)
    before_live = live_snapshot()
    template = {t['id']: t for t in data['themes'] if t['id'] in ('DVRT', 'DVRT_New')}
    assert set(template) == {'DVRT', 'DVRT_New'}
    data['themes'] = [copy.deepcopy(template['DVRT']), copy.deepcopy(template['DVRT_New'])]
    for name, label in (('ConceptRoyalBlue', 'Royal Blue · 4K'), ('ConceptWhiteLine', 'White Line · 4K')):
        theme = copy.deepcopy(template['DVRT']); theme.update(id=name, label=label); data['themes'].append(theme)
    proof = []; copied = {}; normalized_empty = 0
    for theme in data['themes']:
        name = theme['id']; builtin = name in ('DVRT', 'DVRT_New')
        paint_root = package / 'BuiltinPaints' if builtin else skins
        files = {p.stem: p for atlas in ('engine', 'tender') for p in (paint_root / (name + '_' + atlas)).glob('*.png')}
        assert files, ('Missing theme paint files', name, paint_root)
        for material in theme['materials']:
            for kind in MAP_KEYS:
                original = material.get(kind); descriptor = clean_descriptor(original)
                if original is not None and descriptor is None:
                    normalized_empty += 1
                material[kind] = descriptor
                if descriptor is None:
                    continue
                paint_source = files.get(descriptor.get('name')) if kind != 'ao' else None
                if paint_source is not None:
                    filename = paint_source.stem + '_viewerMR.png' if kind == 'mr' else paint_source.name
                    relative = PurePosixPath('themes') / name / filename
                    target = asset_path(assets, relative); target.parent.mkdir(parents=True, exist_ok=True)
                    source_hash = sha(paint_source); key = (name, kind, str(paint_source))
                    if key not in copied:
                        # Always replace/regenerate on this explicit staging
                        # pass; existence alone never proves a copy is current.
                        if kind == 'mr':
                            convert_mr(paint_source, target)
                        else:
                            shutil.copyfile(paint_source, target)
                            assert sha(target) == source_hash
                        copied[key] = sha(target)
                    else:
                        assert sha(target) == copied[key]
                    descriptor['file'] = relative.as_posix()
                    proof.append(dict(theme=name, material=material['name'], kind=kind,
                                      source=str(paint_source), source_sha256=source_hash,
                                      viewer=str(target), viewer_sha256=sha(target),
                                      conversion='sRGB metal-red to linear B; 1-alpha roughness G' if kind == 'mr' else 'exact PNG copy'))
                target = asset_path(assets, descriptor['file'])
                assert target.is_file(), ('Missing exported or copied texture', name, material['name'], kind, target)
                descriptor['sha256'] = sha(target)
                if kind == 'ao':
                    proof.append(dict(theme=name, material=material['name'], kind='ao',
                                      viewer=str(target), viewer_sha256=descriptor['sha256'],
                                      name=descriptor.get('name'), packed=bool(material.get('packedAO')),
                                      conversion='unchanged native-exported linear private AO' if material.get('packedAO') else 'unchanged native-exported linear public green AO on transformed UV0'))
            if material.get('ao') and not material.get('packedAO') and material.get('albedo'):
                assert material['ao']['repeat'] == material['albedo']['repeat'] and material['ao']['offset'] == material['albedo']['offset'], ('Public AO does not follow MainTex_ST', name, material['name'])
            assert isinstance(material.get('color'), list) and len(material['color']) >= 3
        assert len(theme['materials']) == len(template['DVRT']['materials'])
    # Every theme and clay use the same native material-index/domain AO layout.
    ao_layout = [(m.get('ao'), bool(m.get('packedAO'))) for m in data['themes'][0]['materials']]
    assert any(d is not None for d, packed in ao_layout), 'Export has no private AO for clay'
    for theme in data['themes'][1:]:
        assert [(m.get('ao'), bool(m.get('packedAO'))) for m in theme['materials']] == ao_layout
    for row in data['geometry']:
        assert 0 <= row['material'] < len(ao_layout)
    data['scope'] = ('Static final-candidate CCL LOD0 geometry and current paint PNGs. Browser PBR/studio approximation; '
                     'clay retains each exported private AO domain. Off/Normal0.7/Strong1 use the same private baked maps; public native green AO retains its strength and transformed UV0. '
                     'No Unity procedural/detail shader, animation, weather, gameplay or live repaint acceptance.')
    data['sourceSkinPack'] = str(skins)
    data['paintResolution'] = dict(DVRT=2048, DVRT_New=2048, ConceptRoyalBlue=4096, ConceptWhiteLine=4096)
    data['geometrySHA256'] = sha(geometry)
    data['aoControl'] = dict(off=0, normal=.7, strong=1, sameBakeTexture=True, clayUsesPrivateDomains=True,
                             affectsPrivateGeometryAOOnly=True, publicAOChannel='green', publicAOTransform='MainTex_ST', publicAOStrengthPreserved=True)
    data['viewerRevision'] = '128-staged'
    temporary = metadata.with_suffix('.json.preparing')
    temporary.write_text(json.dumps(data, separators=(',', ':')), encoding='utf-8'); temporary.replace(metadata)
    (assets / 'texture-provenance.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
    assert sha(bundle) == source_sha, 'Source bundle changed during preparation'
    assert live_snapshot() == before_live, 'Live127 viewer or assets changed'
    report = dict(status='staged_assets128_prepared_requires_browser_validation', source_bundle=str(bundle),
                  bundle_sha256=source_sha, assets=str(assets), skins=str(skins), themes=[t['id'] for t in data['themes']],
                  geometry_entries=len(data['geometry']), triangles=data['triangles'],
                  native_ao_materials=sum(d is not None and packed for d, packed in ao_layout),
                  native_ao_domains=sorted({d['file'] for d, packed in ao_layout if d is not None and packed}),
                  native_public_ao_materials=sum(d is not None and not packed for d, packed in ao_layout),
                  normalized_empty_descriptors=normalized_empty, paint_bindings=sum(p['kind'] != 'ao' for p in proof),
                  texture_URLs_versioned_by_actual_sha256=True, stale_existing_paint_files_refreshed=True,
                  live127_files_and_assets_unchanged=True, source_bundle_unchanged=True,
                  note='review128.html uses assets128. A custom staged assets path is for preparation/audit only.')
    (assets / 'viewer-prepare-receipt.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
