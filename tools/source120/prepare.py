from pathlib import Path
import json, sys, shutil, hashlib, collections
R = Path(__file__).resolve().parents[2]
S = Path('B:/GitHub repo/ccl_5AT/work/source-1.2')
P = S/'Wardale 5AT Source 1.2'/'UnityProject'
B = R/'build_out/release120/Wardale 5AT/ccl_bundle'
sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy

def main():
    assert hashlib.sha256(B.read_bytes()).hexdigest() == 'ce05a5e7861fa44bda92aede2d23fc7268f8d301d8ab180be2c724b5af2b5bd8'
    assert not P.exists()
    S.mkdir(exist_ok=True)
    shutil.copytree(R/'PROTO 5AT/Assets/CarCreator',P/'Assets/CarCreator')
    shutil.copytree(R/'PROTO 5AT/ProjectSettings',P/'ProjectSettings')
    shutil.copytree(R/'PROTO 5AT/Packages',P/'Packages')
    # Editor helpers use only the current SDK. No old generator or asset stages.
    (P/'Assets/Editor').mkdir()
    sh=P/'Assets/Wardale5AT/Shaders';sh.mkdir(parents=True)
    for folder in ['Shaders','AO100']:
        for f in (R/'PROTO 5AT/Assets/5AT'/folder).iterdir():
            if f.is_file() and f.suffix in {'.shader','.cginc'} and 'Review' not in f.name:
                shutil.copy2(f,sh/f.name)
    e=UnityPy.load(str(B));types=collections.Counter(o.type.name for o in e.objects)
    raw=[]
    for o in e.objects:
        if o.type.name=='MonoBehaviour':
            t=o.read_typetree()
            raw.append(dict(id=str(o.path_id),json=json.dumps({k:v for k,v in t.items() if not k.startswith('m_')},separators=(',',':'))))
    (S/'raw-serialized.json').write_text(json.dumps(dict(rows=raw),separators=(',',':')),encoding='utf-8')
    inventory=[]
    for o in e.objects:
        if o.type.name in {'Shader','Texture2D','AudioClip','MonoScript','AssetBundle'}:
            t=o.read_typetree();inventory.append(dict(id=str(o.path_id),type=o.type.name,name=t.get('m_Name',''),scriptclass=t.get('m_ClassName',''),assembly=t.get('m_AssemblyName','')))
    (S/'inventory.json').write_text(json.dumps(dict(types=types,objects=inventory),indent=2),encoding='utf-8')
    print(json.dumps(dict(project=str(P),types=types,custom_serialized=len(raw),shaders=[r['name'] for r in inventory if r['type']=='Shader'],audio=[r['name'] for r in inventory if r['type']=='AudioClip']),indent=2))
if __name__=='__main__': main()
