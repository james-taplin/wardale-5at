"""Richer Wardale finish, with the clean cab backhead retained in both skins."""
from pathlib import Path
import json,shutil,sys,zipfile
import numpy as np
from PIL import Image
import exterior_liveries as base
ROOT=base.ROOT
OUT=ROOT/'renders/exterior_liveries_v2'
DEST=ROOT/'build_out/5AT_Exterior_Liveries_4K_v1.0.1/5AT_Exterior_Liveries_4K'
original_material=base.material
def material(mat,variant):
    rgb,metal,smooth=original_material(mat,variant)
    if variant=='Wardale':
        changes={'paint_blue':((17,43,91),0,.43),
                 'paint_yellow':((221,157,15),0,.37),
                 'paint_orange':((225,137,13),0,.39),
                 'paint_white':((163,176,181),.30,.43),
                 'steel_dark':((57,65,69),.84,.38),
                 'steel_bright':((145,159,164),.94,.58),
                 'tyre_steel':((140,155,162),.98,.63)}
        return changes.get(mat,(rgb,metal,smooth))
    return rgb,metal,smooth
base.OUT=OUT;base.material=material
def author():
    OUT.mkdir(exist_ok=True)
    for name in ('measured_geometry.json','geometry_source_hashes.json'):
        shutil.copy2(ROOT/'renders/exterior_liveries_v1'/name,OUT/name)
    shutil.copytree(ROOT/'renders/exterior_liveries_v1/artwork',OUT/'artwork',dirs_exist_ok=True)
    shutil.copytree(ROOT/'textures',OUT/'sources/textures',dirs_exist_ok=True)
    base.author()
def package():
    # Preserve stable theme identities so existing selected skins remain valid.
    source=ROOT/'build_out/5AT_Exterior_Liveries_4K/5AT_Exterior_Liveries_4K'
    shutil.copytree(source,DEST,dirs_exist_ok=True)
    info=json.loads((DEST/'Info.json').read_text());info['Version']='1.0.1'
    (DEST/'Info.json').write_text(json.dumps(info,indent=2))
    readme=(source/'README.txt').read_text()
    readme=readme.replace('5AT EXTERIOR LIVERIES — 4K','5AT EXTERIOR LIVERIES — 4K — version 1.0.1')
    readme=readme.replace('Cab materials and mesh/UV layout are unchanged.',
        'Both skins include the richer 0.1.22 backhead; mesh/UV layout is unchanged.')
    readme=readme.replace('The checkpoint-31 model fixes remain in the separate 0.1.21 locomotive build.',
        'Use with the separate 0.1.22 cab material update, which retains the model fixes.\nWardale blue, yellow and lining are richer, with restrained paint gloss.')
    readme=readme.replace('renders/exterior_liveries_v1','renders/exterior_liveries_v2')
    (DEST/'README.txt').write_text(readme)
    checks=[]
    def check(ok,msg):
        checks.append(dict(passed=bool(ok),check=msg))
        if not ok:raise AssertionError(msg)
    for row in json.loads((OUT/'geometry_source_hashes.json').read_text(encoding='utf-8-sig')):
        check(base.sha(ROOT/row['path']).lower()==row['sha256'].lower(),'Preserved UV/model baseline: '+row['path'])
    for v in base.VARIANTS:
        for atlas in ('engine','tender'):
            for mode in base.CHANNELS:
                name=f'5AT_{atlas}_{mode}.png';a=np.array(Image.open(OUT/v/name))
                check(a.shape==(4096,4096,4),f'{v}/{name} native 4K RGBA')
                if atlas=='engine':
                    mask=np.array(Image.open(ROOT/'renders/cab_materials_v2/layers/engine_edit_mask_4K.png'))>0
                    cab=np.array(Image.open(ROOT/'textures'/name))
                    channels=[0,2,3] if mode=='metallic' else [0,1,2,3]
                    check(np.array_equal(a[mask][:,channels],cab[mask][:,channels]),f'{v}/{mode}: new cab backhead retained')
                if mode=='metallic':
                    a[:,:,1]=255;r=a[:,:,0].astype(np.float32)/255
                    a[:,:,0]=np.uint8(np.clip(np.where(r<=.0031308,r*12.92,1.055*r**(1/2.4)-.055)*255+.5,0,255))
                    decoded=a[:,:,0]/255.;decoded=np.where(decoded<=.04045,decoded/12.92,((decoded+.055)/1.055)**2.4)
                    check(np.max(np.abs(decoded-r))<.0045,f'{v}/{atlas}: SkinManager sRGB metallic compensation')
                Image.fromarray(a).save(DEST/(v+'_'+atlas)/name)
                preview=ROOT/'PROTO 5AT/Assets/5AT/ExteriorReview'/v/name
                shutil.copy2(DEST/(v+'_'+atlas)/name,preview)
    manifest={str(p.relative_to(DEST)):base.sha(p) for p in DEST.rglob('*') if p.is_file() and p.name!='file_sha256.json'}
    (DEST/'file_sha256.json').write_text(json.dumps(manifest,indent=2))
    (OUT/'package_validation.json').write_text(json.dumps(dict(checks=checks,failures=0,files=manifest),indent=2))
    with zipfile.ZipFile(DEST.parent/'5AT_Exterior_Liveries_4K_v1.0.1.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in DEST.rglob('*'):
            if p.is_file():z.write(p,p.relative_to(DEST.parent))
    print('PASS',len(checks),'skin packaging checks; staged',DEST)
if __name__=='__main__':globals()[sys.argv[1]]()
