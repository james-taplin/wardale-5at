"""Assemble the combined 5AT Skin Manager pack for UV layout 2 (model 0.9+).

python package.py <version>
Reads textures/uv_layout2/skins/<Skin>/ and SharedCab/, writes
build_out/5AT_Wardale_Liveries_<version>/5AT_Wardale_Liveries/ and a zip next to it.
"""
import sys, json, hashlib, shutil, zipfile
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SK = ROOT / 'textures/uv_layout2/skins'
VERSION = sys.argv[1] if len(sys.argv) > 1 else '1.0.0'
MOD = '5AT_Wardale_Liveries'
OUT = ROOT / 'build_out' / f'{MOD}_{VERSION}'
DEST = OUT / MOD
THEMES = [
    ('WardaleService', '5AT Wardale Blue Service', '#1E3976', '#EC981A', '#B8C2C8'),
    ('WardaleHardWorked', '5AT Wardale Blue Hard Worked', '#22385E', '#B88A3E', '#8F9A98'),
    ('DVRTMaintained', '5AT DVRT Black Maintained', '#101112', '#D6CCAA', '#B8C2C8'),
    ('DVRTWorkhorse', '5AT DVRT Black Workhorse', '#1E2021', '#857C66', '#8F9A98'),
]
CHANNELS = ('albedo', 'metallic', 'normal')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    if DEST.exists(): shutil.rmtree(DEST)
    DEST.mkdir(parents=True)
    for key, name, *_ in THEMES:
        for car, cid, atlases in (('engine', 'PROTO5AT', [(key, 'engine'), ('SharedCab', 'cab')]),
                                  ('tender', 'PROTO5AT_tender', [(key, 'tender')])):
            d = DEST / f'{key}_{car}'; d.mkdir()
            (d / 'skin.json').write_text(json.dumps({'Name': name, 'CarId': cid, 'BaseTheme': 'DVRT'}, indent=2))
            for src, atlas in atlases:
                for ch in CHANNELS:
                    p = SK / src / f'5AT_{atlas}_{ch}.png'
                    im = Image.open(p)
                    assert im.size == (4096, 4096) and im.mode == 'RGBA', p
                    shutil.copy2(p, d / p.name)
    info = {'Id': MOD, 'DisplayName': '5AT Wardale Liveries 4K (optional)', 'Version': VERSION, 'Author': 'james-taplin & Claude',
            'ManagerVersion': '0.27.3', 'Requirements': ['SkinManagerMod', 'DVCustomCarLoader', 'PROTO5AT-0.9.0'],
            'LoadAfter': ['SkinManagerMod', 'DVCustomCarLoader', 'PROTO5AT']}
    (DEST / 'Info.json').write_text(json.dumps(info, indent=2))
    themes = {'Version': '2.0.1', 'Themes': [dict(Name=n, HideFromStores=False, PreventRandomSpawning=True, CanPrice=25000,
                                                   LabelBaseColor=b, LabelAccentColorA=a1, LabelAccentColorB=a2)
                                              for _, n, b, a1, a2 in THEMES]}
    (DEST / 'theme_config.json').write_text(json.dumps(themes, indent=2))
    (DEST / 'README.txt').write_text((ROOT / 'tools/uv2/PACK_README.txt').read_text(encoding='utf-8').replace('{VERSION}', VERSION), encoding='utf-8')
    files = sorted(p for p in DEST.rglob('*') if p.is_file())
    (DEST / 'file_sha256.json').write_text(json.dumps({str(p.relative_to(DEST)).replace('\\', '/'): sha(p) for p in files}, indent=1))
    z = OUT / f'{MOD}_{VERSION}.zip'
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(DEST.rglob('*')):
            zf.write(p, Path(MOD) / p.relative_to(DEST))
    print('packed', z, round(z.stat().st_size / 1e6, 1), 'MB', len(files), 'files')


if __name__ == '__main__':
    main()
