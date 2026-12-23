from pathlib import Path
import shutil,json,hashlib
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'reference/cp51_before_tender_sides'
assert not out.exists();out.mkdir()
for name in ('unity_src','docs'):shutil.copytree(ROOT/name,out/name)
for name in ('README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','HANDOFF.md','PROGRESS.md'):shutil.copy2(ROOT/name,out/name)
game=Path('B:/SteamLibrary/steamapps/common/Derail Valley/Mods');shutil.copytree(game/'PROTO 5AT',out/'installed028')
source=Path('B:/GitHub repo/ccl_5AT/skins/Projects/5AT_SOL_4K_Proof');evidence=out/'sol_evidence';evidence.mkdir()
for name in ('DeliveredV100_close.png','ConstantSurface_close.png','NoShadows_close.png','UnlitConstant_close.png'):shutil.copy2(source/'previews/line_diagnostic'/name,evidence/name)
for name in ('components.json','tender_native_tangent_mesh.json'):shutil.copy2(source/'sources'/name,evidence/name)
shutil.copy2(source/'reports/line_diagnostic.txt',evidence/'line_diagnostic.txt')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
names=['PROTO 5AT','Wardale_Brakes','DVLocoBogieVisuals','FiremanAssistant','SkinManagerMod']+[p.name for p in game.glob('5AT*') if p.is_dir()]
rows={}
for name in set(names):
 p=game/name;rows[str(p)]=dict(exists=p.exists(),files={str(f.relative_to(p)):sha(f) for f in p.rglob('*') if f.is_file()})
(out/'packages_before_build.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('Preserved 0.2.8 source/package and pinned SOL diagnostic evidence.')
