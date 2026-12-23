from pathlib import Path
import os,json,hashlib,zipfile,re,time
R=Path(__file__).resolve().parents[2];W=Path('B:/GitHub repo/ccl_5AT/work/source-1.2');O=Path('B:/GitHub repo/ccl_5AT/source-release-1.2');F=O/'Wardale 5AT Source 1.2'
Z=O/'Wardale 5AT 1.2 Full Source.zip'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def allowed(p):
 rel=p.relative_to(F);parts=rel.parts
 if any(s.lower() in {'library','temp','logs','usersettings','obj','__pycache__','.git','.vs','build'} for s in parts):return False
 if len(parts)>1 and parts[0]=='Runtime' and parts[1]=='bin':return False
 if parts[0]=='UnityProject' and len(parts)>1 and parts[1] not in {'Assets','Packages','ProjectSettings'}:return False
 if p.suffix.lower() in {'.zip','.7z','.rar','.unitypackage','.pyc','.log','.pdb','.blend1','.blend2','.sln','.csproj'}:return False
 if p.name in {'SourceRoundtripChecks.cs','SourceRoundtripChecks.cs.meta','SourceSnapshot.cs','SourceSnapshot.cs.meta'}:return False
 return True
def main():
 assert not Z.exists()
 assert json.loads((W/'ccl-import/serialization-checks.json').read_text())['status']=='passed_exact_CCL_custom_serialization_with_negative_control'
 assert json.loads((W/'blender-check.json').read_text())['status']=='passed'
 comparison=json.loads((W/'roundtrip-comparison.json').read_text());assert not comparison['missing'];assert all(r['payload_exact'] and r['old_readable']==r['new_readable'] for r in comparison['textures'])
 assert sha(F/'Runtime/bin/Wardale5ATPaints.dll')=='e9941d6570d6d691523a5b160063909b04f576321999e619d483a7f7c9f48d0f'
 report=F/'Documentation/Validation.txt';text=report.read_text()
 if 'with a known malformed negative control.' not in text:text=text.replace('These are static source/build/import checks.','The rebuilt bundle also passed the installed CCL custom-serialization import\nwith a known malformed negative control. The Blender file reopened with all\neight image resources packed; selected-mesh exchange preserved the independent\nthree-coordinate AO UV channel.\n\nThese are static source/build/import checks.')
 report.write_text(text,encoding='utf-8')
 files=[]
 for root,dirs,names in os.walk(F):
  dirs[:]=[d for d in dirs if allowed(Path(root)/d)]
  files.extend(Path(root)/name for name in names if allowed(Path(root)/name))
 files.sort();rels=[p.relative_to(F).as_posix() for p in files]
 assert len(rels)==len(set(r.lower() for r in rels))
 assert {p.relative_to(F).as_posix() for p in files if p.suffix.lower()=='.dll'}=={'UnityProject/Assets/CarCreator/Bin/CCL.Creator.dll','UnityProject/Assets/CarCreator/Bin/CCL.Types.dll','UnityProject/Assets/CarCreator/Bin/DVLangHelper.Data.dll'}
 assert not any(re.search(r'(^|/)(HANDOFF|PROGRESS|AGENTS|CLAUDE)',r,re.I) for r in rels)
 required=['START HERE.md','Build.ps1','Model/Wardale 5AT 1.2.blend','Model/Original running gear rig.blend','Runtime/Wardale5ATBurner.cs','Runtime/Wardale5ATPaints.cs','Runtime/Wardale5ATAudio.cs','Runtime/Build.ps1','Painting/Texture index.json','UnityProject/Packages/manifest.json','UnityProject/ProjectSettings/ProjectVersion.txt']
 assert all(r in rels for r in required)
 for p in files:
  if p.relative_to(F).parts[0]=='UnityProject' and p.suffix in {'.prefab','.asset','.mat','.anim','.controller','.unity'} and p.stat().st_size<10000000:
   data=p.read_text(encoding='utf-8',errors='replace')
   assert not re.search(r'fileID: (?!0[,}])(-?\d+),\s*guid: 0{32}',data),p
 print('Source scope validated',len(files),'files',sum(p.stat().st_size for p in files),'uncompressed bytes',flush=True)
 manifest=[];started=time.time()
 with zipfile.ZipFile(Z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
  for i,p in enumerate(files):
   rel=p.relative_to(F).as_posix();digest=sha(p);z.write(p,'Wardale 5AT Source 1.2/'+rel);manifest.append(dict(path=rel,bytes=p.stat().st_size,sha256=digest))
   if i%400==0:print('Archived',i,'of',len(files),'elapsed',round(time.time()-started),'s',flush=True)
 print('Verifying complete ZIP',flush=True)
 with zipfile.ZipFile(Z) as z:
  assert z.testzip() is None
  assert len(z.namelist())==len(files)
  for i,row in enumerate(manifest):
   h=hashlib.sha256()
   with z.open('Wardale 5AT Source 1.2/'+row['path']) as f:
    for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
   assert h.hexdigest()==row['sha256'],row['path']
 result=dict(status='verified_contributor_source_archive',version='1.2',zip=str(Z),bytes=Z.stat().st_size,sha256=sha(Z),file_count=len(files),uncompressed_bytes=sum(r['bytes'] for r in manifest),original_release_bundle_sha256='ce05a5e7861fa44bda92aede2d23fc7268f8d301d8ab180be2c724b5af2b5bd8',runtime_rebuild_exact=True,source_build_and_native_CCL_import_passed=True,blender_open_and_AO_UV_exchange_passed=True,game_not_installed=True,files=manifest)
 (O/'SOURCE_PACKAGE_VERIFICATION.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
 (O/'SHA256SUMS.txt').write_text(result['sha256']+'  '+Z.name+'\n',encoding='utf-8')
 print(json.dumps({k:v for k,v in result.items() if k!='files'},indent=2),flush=True)
if __name__=='__main__':main()
