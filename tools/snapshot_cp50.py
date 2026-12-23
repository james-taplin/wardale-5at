from pathlib import Path
import json,shutil,hashlib
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'reference/cp50_before_rear_door'
assert not out.exists()
out.mkdir()
for name in ('unity_src','docs'):
 shutil.copytree(ROOT/name,out/name)
for name in ('README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','HANDOFF.md','PROGRESS.md'):
 shutil.copy2(ROOT/name,out/name)
game=Path('B:/SteamLibrary/steamapps/common/Derail Valley/Mods')
shutil.copytree(game/'PROTO 5AT',out/'installed027')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
names=['PROTO 5AT','Wardale_Brakes','DVLocoBogieVisuals','FiremanAssistant','SkinManagerMod']+[p.name for p in game.glob('5AT*') if p.is_dir()]
rows={}
for name in set(names):
 p=game/name;rows[str(p)]=dict(exists=p.exists(),files={str(f.relative_to(p)):sha(f) for f in p.rglob('*') if f.is_file()})
(out/'packages_before_build.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('Preserved source, docs, installed 0.2.7 and separate package hashes.')
