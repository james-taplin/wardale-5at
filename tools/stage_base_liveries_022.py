"""Promote the installed, current Skin Manager pixels without editing either skin pack."""
from pathlib import Path
import hashlib, json, shutil
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
INSTALLED=Path(r'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\5AT_Exterior_Liveries_4K')
SOURCE=ROOT/'build_out/5AT_Exterior_Liveries_4K/5AT_Exterior_Liveries_4K'
CURRENT_SOURCE=ROOT/'build_out/5AT_Exterior_Liveries_4K_v1.0.1/5AT_Exterior_Liveries_4K'
EVIDENCE=ROOT/'reference/cp44_before_base_paints'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def inventory(folder):return {str(p.relative_to(folder)).replace('\\','/'):sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}

EVIDENCE.mkdir(parents=True,exist_ok=True)
snapshot=EVIDENCE/'skin_packs_before.json'
before={'installed':inventory(INSTALLED),'source':inventory(SOURCE)}
if snapshot.exists():
    assert json.loads(snapshot.read_text(encoding='utf-8'))==before,'A skin pack has changed since the snapshot; inspect before proceeding.'
else:
    snapshot.write_text(json.dumps(before,indent=2),encoding='utf-8')
    for name in ['README.txt','HANDOFF.md','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','PROGRESS.md']:
        shutil.copy2(ROOT/name,EVIDENCE/name)
    shutil.copytree(ROOT/'docs',EVIDENCE/'docs',dirs_exist_ok=True)
    legacy=EVIDENCE/'textures';legacy.mkdir(exist_ok=True)
    for p in (ROOT/'textures').glob('*.png'):shutil.copy2(p,legacy/p.name)
current_snapshot=EVIDENCE/'current_source_skin_before.json'
current=inventory(CURRENT_SOURCE)
if current_snapshot.exists():assert json.loads(current_snapshot.read_text(encoding='utf-8'))==current
else:current_snapshot.write_text(json.dumps(current,indent=2),encoding='utf-8')
rows=[]
for finish,skin in [('WardaleNew','Wardale'),('DVRT','DVRT')]:
    dest=ROOT/'textures/base_liveries'/finish;dest.mkdir(parents=True,exist_ok=True)
    for group in ['engine','tender']:
        for channel in ['albedo','metallic','normal']:
            name=f'5AT_{group}_{channel}.png';delivery=INSTALLED/f'{skin}_{group}'/name
            master=ROOT/'renders/exterior_liveries_v2'/skin/name
            original=delivery
            if channel=='metallic':
                # Skin Manager's delivery R is gamma encoded. CCL Standard needs the linear master.
                authored=np.array(Image.open(master));packed=np.array(Image.open(delivery))
                r=authored[:,:,0].astype(np.float32)/255
                encoded=np.uint8(np.clip(np.where(r<=.0031308,r*12.92,1.055*r**(1/2.4)-.055)*255+.5,0,255))
                assert np.array_equal(encoded,packed[:,:,0]),f'Metallic master does not reproduce current delivery: {skin}/{group}'
                assert np.array_equal(authored[:,:,3],packed[:,:,3]),'Smoothness differs from current delivery'
                original=master
            else:assert sha(master)==sha(delivery),'Authoring master differs from current delivered art'
            shutil.copy2(original,dest/name)
            # Retain the blue atlas asset names/GUIDs used by existing saved cars and skins.
            unity=ROOT/'PROTO 5AT/Assets/5AT'/('Textures' if finish=='WardaleNew' else 'BaseLiveries/DVRT')
            unity.mkdir(parents=True,exist_ok=True);shutil.copy2(original,unity/name)
            if finish=='WardaleNew':shutil.copy2(original,ROOT/'textures'/name)
            rows.append(dict(finish=finish,name=name,source=str(original),sha256=sha(original),delivery=str(delivery),deliverySha256=sha(delivery),encoding='linear metallic master with identical smoothness' if channel=='metallic' else 'exact installed delivery'))
assert before=={'installed':inventory(INSTALLED),'source':inventory(SOURCE)},'Skin pack modified during staging'
assert current==inventory(CURRENT_SOURCE),'Current source skin pack modified during staging'
(ROOT/'textures/base_liveries/provenance.json').write_text(json.dumps(dict(source='Current Skin Manager artwork; matching linear masters for native metallic import',maps=rows,skinFilesUnchanged=before,currentSourceSkinFilesUnchanged=current),indent=2),encoding='utf-8')
print(f'Promoted {len(rows)} exact exterior maps; {len(before["installed"])} installed and {len(before["source"])} source skin-pack files unchanged.')
