from pathlib import Path
import sys,json,re,hashlib,shutil
R=Path(__file__).resolve().parents[2];W=Path('B:/GitHub repo/ccl_5AT/work/source-1.2');F=Path('B:/GitHub repo/ccl_5AT/source-release-1.2/Wardale 5AT Source 1.2')
sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
e=UnityPy.load(str(R/'build_out/release120/Wardale 5AT/ccl_bundle'))
out=F/'Painting/Embedded maps';out.mkdir(parents=True,exist_ok=True);rows=[]
paths={}
for line in (W/'export-objects.tsv').read_text().splitlines():
 parts=line.split('\t')
 if len(parts)>=4:paths[parts[0]]=parts[3]
for o in e.objects:
 if o.type.name!='Texture2D':continue
 t=o.read();name=re.sub(r'[^a-zA-Z0-9_. -]','_',t.m_Name)+'__'+str(o.path_id)+'.png'
 file=out/name;t.image.save(file,compress_level=4)
 rows.append(dict(name=t.m_Name,path_id=str(o.path_id),unity_asset=paths[str(o.path_id)],png='Painting/Embedded maps/'+name,width=t.m_Width,height=t.m_Height,native_format=t.m_TextureFormat,mips=t.m_MipCount,linear=t.m_ColorSpace==0,raw_sha256=hashlib.sha256(t.get_image_data()).hexdigest()))
(F/'Painting/Texture index.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
shutil.copytree(R/'textures/uv_layout2/detail',F/'Painting/Original detail sources',dirs_exist_ok=True)
for name in ['kin.py','design.py']:
 shutil.copy2(R/'blender'/name,F/'Model'/name)
print('Exported',len(rows),'exact decoded top-level paint and AO maps')
