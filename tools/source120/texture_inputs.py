from pathlib import Path
import json,sys,shutil
R=Path(__file__).resolve().parents[2];W=Path('B:/GitHub repo/ccl_5AT/work/source-1.2');P=W/'Wardale 5AT Source 1.2/UnityProject'
sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
e=UnityPy.load(str(R/'build_out/release120/Wardale 5AT/ccl_bundle'))
out=W/'texture-data';out.mkdir(exist_ok=True);rows=[]
for o in e.objects:
 if o.type.name!='Texture2D':continue
 t=o.read();data=bytes(t.get_image_data());(out/(str(o.path_id)+'.bin')).write_bytes(data)
 rows.append(dict(id=str(o.path_id),width=t.m_Width,height=t.m_Height,format=t.m_TextureFormat,mips=t.m_MipCount,linear=t.m_ColorSpace==0))
(W/'textures.json').write_text(json.dumps(dict(rows=rows)),encoding='utf-8')
for sub in ['Clips','Animators']:
 target=P/'Assets/Wardale5AT/AnimationSource'/sub
 target.mkdir(parents=True,exist_ok=True)
 for f in (R/'PROTO 5AT/Assets/5AT/Generated'/sub).iterdir():
  if f.is_file():shutil.copy2(f,target/f.name)
print('Prepared',len(rows),'complete texture payloads and original editable animation graph')
