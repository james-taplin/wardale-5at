"""Populate local browser variants using exact current paint PNGs."""
from pathlib import Path
import copy,hashlib,json,shutil
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2]
V=Path(r'B:\GitHub repo\ccl_5AT\reviews\5AT Interactive 3D Review')
BASE=R/'build_out/artwork127_tender_only_charging/Wardale 5AT'
SKINS=R/'build_out/artwork126_wordmark_aa_v2/5AT_Artwork_Concept_Liveries_4K'
def main():
    p=V/'assets/model.json';m=json.loads(p.read_text(encoding='utf-8'))
    assert m['status'].startswith('exported_staged_native')
    m['themes']=m['themes'][:2]
    for name,label in [('ConceptRoyalBlue','Royal Blue · 4K'),('ConceptWhiteLine','White Line · 4K')]:
        t=copy.deepcopy(m['themes'][0]);t['id']=name;t['label']=label;m['themes'].append(t)
    proof=[]
    for theme in m['themes']:
        name=theme['id'];builtin=name in ['DVRT','DVRT_New'];src=BASE/'BuiltinPaints'if builtin else SKINS
        files={p.stem:p for folder in ['engine','tender'] for p in (src/(name+'_'+folder)).glob('*.png')}
        dest=V/'assets/themes'/name;dest.mkdir(parents=True,exist_ok=True)
        for material in theme['materials']:
            for kind in ['albedo','normal','mr']:
                d=material.get(kind)
                if not d or d['name']not in files:continue
                source=files[d['name']]
                if kind=='mr':
                    target=dest/(source.stem+'_viewerMR.png')
                    if not target.exists():
                        a=np.asarray(Image.open(source).convert('RGBA'));metal=a[:,:,0].astype('f4')/255;metal=np.where(metal<=.04045,metal/12.92,((metal+.055)/1.055)**2.4)
                        out=np.zeros(a.shape,dtype='u1');out[:,:,1]=255-a[:,:,3];out[:,:,2]=np.rint(metal*255).astype('u1');out[:,:,3]=255;Image.fromarray(out).save(target)
                else:
                    target=dest/source.name
                    if not target.exists():shutil.copy2(source,target)
                d['file']=target.relative_to(V/'assets').as_posix()
                proof.append(dict(theme=name,map=kind,source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),viewer=str(target)))
        # Native switches already define their material colour/tint and PBR maps.
    for theme in m['themes']:
        for mat in theme['materials']:
            for kind in ['albedo','normal','mr','ao']:
                if not (mat.get(kind)or{}).get('file'):mat[kind]=None
    m['scope']='Static staged CCL LOD0 geometry with actual paint PNGs. Browser PBR/studio approximation; Unity procedural/detail shaders, dynamic text, animation, weather and gameplay are not simulated.'
    m['sourceSkinPack']=str(SKINS);m['paintResolution']={'DVRT':2048,'DVRT_New':2048,'ConceptRoyalBlue':4096,'ConceptWhiteLine':4096}
    p.write_text(json.dumps(m,separators=(',',':')),encoding='utf-8')
    (V/'assets/texture-provenance.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(themes=[t['id']for t in m['themes']],geometry=len(m['geometry']),triangles=m['triangles'],paint_bindings=len(proof))))
if __name__=='__main__':main()
