"""Verify delivered images, layered templates, normalized SVGs and OBJ references."""
from pathlib import Path
import json,zipfile,xml.etree.ElementTree as ET,hashlib,math
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Paint Kit';checks=[]
def check(ok,name):
    checks.append({'passed':bool(ok),'check':name})
    if not ok:raise AssertionError(name)
for group in ('engine','tender','cab'):
    folder=OUT/('Cab' if group=='cab' else 'Exterior')/group;paths=[]
    for label,size in (('2K',2048),('4K',4096)):
        for name in ('UV_wire','Part_colours','Part_labels'):
            file=folder/f'{name}_{label}.png'
            with Image.open(file) as im:check(im.size==(size,size) and im.mode=='RGBA',f'{group}/{file.name} size and alpha')
        with zipfile.ZipFile(folder/f'5AT_{group}_paint_{label}.ora') as z:
            check(z.testzip() is None,f'{group} {label} layered archive integrity')
            check(z.read('mimetype')==b'image/openraster',f'{group} {label} OpenRaster format')
            tree=ET.fromstring(z.read('stack.xml'))
            check(tree.attrib['w']==str(size) and tree.attrib['h']==str(size),f'{group} {label} layer canvas size')
            check(len(tree.findall('./stack/layer'))==5,f'{group} {label} five separated paint/guide layers')
            for layer in tree.findall('./stack/layer'):
                with z.open(layer.attrib['src']) as f:
                    with Image.open(f) as im:check(im.size==(size,size),f'{group} {label} layer {layer.attrib["name"]} dimensions')
        tree=ET.parse(folder/f'UV_wire_{label}.svg')
        paths.append([n.attrib['d'] for n in tree.iter('{http://www.w3.org/2000/svg}path')])
    check(paths[0]==paths[1],group+' 2K/4K normalized UV coordinates identical')
    for mode in ('albedo','metallic','normal'):
        file=folder/f'5AT_{group}_{mode}_4K.png'
        with Image.open(file) as im:check(im.size==(4096,4096),file.name+' full 4K base')
        source=ROOT/f'textures/5AT_{group}_{mode}.png'
        check(hashlib.sha256(source.read_bytes()).digest()==hashlib.sha256(file.read_bytes()).digest(),file.name+' matches built base map')
preview=OUT/'3D Preview';v=vt=vn=faces=0;largest=0
for line in (preview/'5AT_paint_reference.obj').read_text().splitlines():
    if line.startswith('v '):v+=1
    elif line.startswith('vt '):vt+=1
    elif line.startswith('vn '):vn+=1
    elif line.startswith('f '):
        faces+=1
        for ref in line.split()[1:]:
            ids=[int(x) for x in ref.split('/')];largest=max(largest,*ids)
check(v==vt==vn and v>=largest,'OBJ vertex/UV/normal counts and face indices valid')
check(faces>100000,'Assembled OBJ has the expected full-detail geometry')
for line in (preview/'5AT_paint_reference.mtl').read_text().splitlines():
    if line.startswith('map_Kd '):check((preview/line[7:]).is_file(),'OBJ texture reference '+line[7:])
check(json.loads((ROOT/'renders/textured_current/paint_overlap_audit.json').read_text())['passed'],'Final 4K overlap audit passed')
check(not json.loads((ROOT/'renders/textured_current/paint_geometry_audit.json').read_text())['geometry_or_transform_changes'],'Canonical geometry unchanged after inherited instrument calibration')
validation=OUT/'Validation';validation.mkdir(exist_ok=True)
(validation/'kit_checks.json').write_text(json.dumps({'checks':checks,'failures':sum(not c['passed'] for c in checks),'obj_triangles':faces},indent=2))
print(len(checks),'paint kit checks passed; OBJ triangles',faces)
