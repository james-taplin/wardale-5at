from pathlib import Path
import json, shutil, sys, collections
R=Path(__file__).resolve().parents[2]; W=Path('B:/GitHub repo/ccl_5AT/work/source-1.2'); D=W/'Wardale 5AT Source 1.2'; P=D/'UnityProject'
sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
e=UnityPy.load(str(R/'build_out/release120/Wardale 5AT/ccl_bundle'))
raw=[];audio=[];scripts=[]
for o in e.objects:
    if o.type.name=='MonoBehaviour':
        t=o.read_typetree();raw.append(dict(id=str(o.path_id),json=json.dumps({k:v for k,v in t.items() if not k.startswith('m_')},separators=(',',':'))))
    if o.type.name=='AudioClip':audio.append(o.read_typetree()['m_Name'])
    if o.type.name=='MonoScript':scripts.append(o.read_typetree()['m_AssemblyName'])
(W/'raw-serialized.json').write_text(json.dumps(dict(rows=raw),separators=(',',':')),encoding='utf-8')
source=R/'PROTO 5AT/Assets/5AT';out=P/'Assets/Wardale5AT/Audio';out.mkdir(parents=True,exist_ok=True)
rows=[]
for name in audio:
    found=[p for p in source.rglob(name+'.*') if p.suffix.lower() in {'.wav','.ogg','.mp3','.aiff'}]
    assert len(found)==1,(name,found)
    p=found[0];shutil.copy2(p,out/p.name);shutil.copy2(str(p)+'.meta',str(out/p.name)+'.meta');rows.append(dict(name=name,source=str(p.relative_to(R))))
(W/'audio-sources.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print(json.dumps(dict(audio=len(rows),script_assemblies=collections.Counter(scripts))))
