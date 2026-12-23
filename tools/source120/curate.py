from pathlib import Path
import json,shutil,sys,re,hashlib
R=Path(__file__).resolve().parents[2];W=Path('B:/GitHub repo/ccl_5AT/work/source-1.2');D=W/'Wardale 5AT Source 1.2';P=D/'UnityProject'
OUT=Path('B:/GitHub repo/ccl_5AT/source-release-1.2');F=OUT/'Wardale 5AT Source 1.2'
def cp(a,b):b.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(a,b)
def main():
 assert (W/'source-check.txt').read_text().startswith('PASS')
 assert not F.exists();F.mkdir(parents=True)
 assets=set((W/'source-assets.txt').read_text().splitlines())
 assets.add('Assets/Editor/WardaleSourceTools.cs')
 for rel in sorted(assets):
  p=P/rel
  if not p.is_file():continue
  cp(p,F/'UnityProject'/rel)
  if Path(str(p)+'.meta').exists():cp(Path(str(p)+'.meta'),Path(str(F/'UnityProject'/rel)+'.meta'))
  par=p.parent
  while par!=P and par!=par.parent:
   meta=Path(str(par)+'.meta')
   if meta.exists():cp(meta,F/'UnityProject'/meta.relative_to(P))
   par=par.parent
 for sub in ['ProjectSettings','Packages']:
  for p in (P/sub).rglob('*'):
   if p.is_file() and p.suffix not in {'.log','.cache'}:cp(p,F/'UnityProject'/p.relative_to(P))
 # Do not leave references to old development scenes in a clean source copy.
 (F/'UnityProject/ProjectSettings/EditorBuildSettings.asset').write_text('%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!1045 &1\nEditorBuildSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 2\n  m_Scenes: []\n  m_configObjects: {}\n',encoding='utf-8')
 for name in ['Wardale5ATPaints.cs','Wardale5ATBurner.cs','Wardale5ATAudio.cs']:cp(R/'runtime'/name,F/'Runtime'/name)
 cp(R/'tools/source120/BuildRuntime.ps1',F/'Runtime/Build.ps1');cp(R/'tools/source120/BuildSource.ps1',F/'Build.ps1')
 release=R/'build_out/release120/Wardale 5AT'
 for sub in ['BuiltinPaints','License']:
  shutil.copytree(release/sub,F/'ModData'/sub)
 for name in ['Info.json','UNLICENSE','PERMISSIONS.txt','AUDIO_CREDITS.txt','SHADER_NOTICES.txt']:cp(release/name,F/'ModData'/name)
 cp(release/'README.txt',F/'Documentation/Operating guide.txt')
 cp(release/'UNLICENSE',F/'UNLICENSE')
 cp(Path('B:/LLW CONVERT/reference/ccl-3.1.9/LICENSE'),F/'ThirdParty/CCL-MIT-LICENSE.txt')
 cp(Path('B:/LLW CONVERT/reference/ccl-3.1.9/CCL.Types/JSONObject/LICENSE.md'),F/'ThirdParty/JSONObject-LICENSE.md')
 cp(R/'renders/textured_current/5AT_running_gear.blend',F/'Model/Original running gear rig.blend')
 for name in ['controls.json','tender.json']:
  if (R/'renders/finish_v1'/name).exists():cp(R/'renders/finish_v1'/name,F/'Model/Rig data'/name)
 # Current optional paints are plain editable sources, not archives or a second build.
 src=R/'build_out/release110_and_artwork100/5AT_Artwork_Concept_Liveries_4K'
 for p in src.rglob('*'):
  if p.is_file() and p.suffix.lower() in {'.png','.json'}:cp(p,F/'Painting/Optional Artwork 4K'/p.relative_to(src))
 # Neutral review shaders and histories are not included. All exact material dependencies are.
 print(json.dumps(dict(source=str(F),unity_files=len(list((F/'UnityProject').rglob('*'))),runtime_sources=3),indent=2))
if __name__=='__main__':main()
