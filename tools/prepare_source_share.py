"""Create a curated contributor copy; never change the working project or installed mod."""
from pathlib import Path
import argparse, collections, datetime, hashlib, json, re, shutil, zipfile
ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'source-snapshots/5AT Source for Sharing'
DEST=PARENT/'Wardale 5AT Source 0.9.5'
arg=argparse.ArgumentParser();arg.add_argument('--finalize',action='store_true');args=arg.parse_args()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
copied=[]
def copy(relative):
 source=ROOT/relative;target=DEST/relative;target.parent.mkdir(parents=True,exist_ok=True)
 shutil.copy2(source,target);assert sha(source)==sha(target);copied.append(relative)
def tree(relative,exclude=lambda p:False):
 for p in sorted((ROOT/relative).rglob('*')):
  if p.is_file() and not exclude(p):copy(p.relative_to(ROOT).as_posix())
def write(relative,text):
 p=DEST/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
def forbidden(p):
 return p.suffix.lower() in {'.zip','.7z','.rar','.gz','.unitypackage','.pyc','.pdb','.log','.blend1','.blend2'} or any(x in p.parts for x in ['Library','Temp','Logs','obj','__pycache__','.git','backups','build_out'])
if not args.finalize:
 if DEST.exists():raise SystemExit('Source copy already exists; refusing to overwrite it.')
 DEST.mkdir(parents=True)
 def asset_excluded(p):
  rel=p.relative_to(ROOT/'PROTO 5AT/Assets').as_posix()
  return forbidden(p) or any(rel==x+'.meta' or rel.startswith(x+'/') for x in ['5AT/ExteriorReview','_CCL_CARS/PROBE LOCO','_CCL_CARS/PROBE TENDER'])
 tree('PROTO 5AT/Assets',asset_excluded)
 tree('PROTO 5AT/ProjectSettings',forbidden)
 for name in ['manifest.json','packages-lock.json']:copy('PROTO 5AT/Packages/'+name)
 tree('unity_src/Editor',forbidden);tree('unity_src/Shaders',forbidden)
 for name in ['export_fbx.py','export_control_frames.py','export_reach_rod_pose.py','lod.py','texture_model.py','cab_paint_regions.py','instrument_art.py','kin.py']:copy('blender/'+name)
 for stage in ['finish_v1','textured_current','lod_current']:
  for name in ['5AT_running_gear.blend','controls.json','tender.json']:copy('renders/'+stage+'/'+name)
 copy('renders/lod_current/lod_manifest.json')
 for name in ['control_frames.json','export_check.csv','export_check.json','reach_rod_pose.json']:copy('export/'+name)
 for p in (ROOT/'textures').iterdir():
  if p.is_file() and p.suffix.lower() in ['.png','.json']:copy(p.relative_to(ROOT).as_posix())
 for folder in ['base_liveries','native_states_uv2_2k']:tree('textures/'+folder,forbidden)
 for name in ['uv2_map.bin','uv2_layout.json','materials_legend.json','uv2_pack_report.json','uv2_engine_islands.png','uv2_tender_islands.png','uv2_cab_islands.png']:copy('textures/uv_layout2/'+name)
 tree('textures/uv_layout2/detail',forbidden)
 tree('Paint Kit UV2',forbidden)
 tree('career',forbidden)
 for name in ['pack.py','uv2lib.py','bake_gbuffer.py','preview.py']:copy('tools/uv2/'+name)
 # Preserve .meta GUIDs. Include any omitted project asset actually referenced
 # by the current authoring graph, without pulling in unrelated probe scenes.
 assets=ROOT/'PROTO 5AT/Assets';guidfiles={}
 for meta in assets.rglob('*.meta'):
  m=re.search(r'^guid: ([0-9a-f]{32})$',meta.read_text(errors='replace'),re.M)
  if m:guidfiles[m.group(1)]=meta.with_suffix('')
 missing=[];closure=[]
 while True:
  additions=set()
  for p in (DEST/'PROTO 5AT/Assets').rglob('*'):
   if not p.is_file() or p.suffix.lower() not in ['.meta','.prefab','.asset','.mat','.controller','.unity','.anim','.overridecontroller']:continue
   for guid in re.findall(r'guid: ([0-9a-f]{32})',p.read_text(errors='replace')):
    original=guidfiles.get(guid)
    if original and original.is_file() and not (DEST/original.relative_to(ROOT)).exists():additions.add(original)
  if not additions:break
  for original in sorted(additions):
   relative=original.relative_to(ROOT).as_posix();copy(relative);copy(relative+'.meta');closure.append(relative)
 write('Documentation/ASSET_DEPENDENCY_CHECK.json',json.dumps({'additional_required_assets':closure,'method':'Transitive GUID references checked against original Assets metadata; Unity/package built-ins are resolved by Unity.'},indent=2)+'\n')
 write('unity_src/Build.ps1',r'''param(
    [string]$UnityPath = $env:UNITY_EDITOR,
    [string]$BlenderPath = $env:BLENDER_EXE,
    [string]$OutputName = ('contributor-' + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss'))
)
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path $PSScriptRoot -Parent
$taskProject = Join-Path $taskRoot 'PROTO 5AT'
foreach ($entry in @(@($UnityPath, 'UnityPath'), @($BlenderPath, 'BlenderPath'))) {
    if (-not $entry[0] -or -not (Test-Path -LiteralPath $entry[0] -PathType Leaf)) { throw ('Provide -' + $entry[1] + ' with the full executable path.') }
}
$taskEditors = Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($taskProject) }
if ($taskEditors) { throw 'Close the source-copy Unity Editor before rebuilding generated prefabs.' }
$taskOutputBase = [IO.Path]::GetFullPath((Join-Path $taskRoot 'build_out'))
$taskOutput = [IO.Path]::GetFullPath((Join-Path $taskOutputBase $OutputName))
if (-not $taskOutput.StartsWith($taskOutputBase + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Output must remain under build_out.' }
New-Item -ItemType Directory -Path $taskOutput -Force | Out-Null
foreach ($script in @('export_control_frames.py', 'export_reach_rod_pose.py')) {
    & $BlenderPath -b (Join-Path $taskRoot 'renders/finish_v1/5AT_running_gear.blend') -P (Join-Path $taskRoot ('blender/' + $script)) -- $taskRoot
    if ($LASTEXITCODE -ne 0) { throw ('Blender extraction failed: ' + $script) }
}
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor/*.cs') -Destination (Join-Path $taskProject 'Assets/5AT/Editor')
Copy-Item -Path (Join-Path $PSScriptRoot 'Shaders/*.shader') -Destination (Join-Path $taskProject 'Assets/5AT/Shaders')
$env:PROTO_OUT = $taskOutput
$env:PROTO_UV2_REQUIRED = '1'
$taskLog = Join-Path $taskOutput 'unity-build.log'
$taskArguments = '-projectPath "' + $taskProject + '" -executeMethod Proto5ATBuild.Build -logFile "' + $taskLog + '"'
$taskProcess = Start-Process -FilePath $UnityPath -ArgumentList $taskArguments -WindowStyle Hidden -PassThru
$taskProcess.WaitForExit()
if ($taskProcess.ExitCode -ne 0 -or (Select-String -LiteralPath $taskLog -Pattern 'error CS\d+|scripts have compile errors' -Quiet)) { throw ('Build failed: ' + $taskLog) }
if (-not (Test-Path -LiteralPath (Join-Path $taskOutput 'Wardale 5AT/ccl_bundle'))) { throw 'Expected bundle was not produced.' }
Write-Output ('Built ' + $taskOutput + '. Nothing was installed into your game.')
''')
 write('unity_src/ExportModel.ps1',r'''param([Parameter(Mandatory=$true)][string]$BlenderPath, [switch]$RegenerateLods)
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path $PSScriptRoot -Parent
if (-not (Test-Path -LiteralPath $BlenderPath -PathType Leaf)) { throw 'Supply the full Blender executable path.' }
if ($RegenerateLods) {
    & $BlenderPath -b (Join-Path $taskRoot 'renders/textured_current/5AT_running_gear.blend') -P (Join-Path $taskRoot 'blender/lod.py') -- (Join-Path $taskRoot 'renders/lod_current')
    if ($LASTEXITCODE -ne 0) { throw 'LOD generation failed.' }
}
& $BlenderPath -b (Join-Path $taskRoot 'renders/lod_current/5AT_running_gear.blend') -P (Join-Path $taskRoot 'blender/export_fbx.py') -- (Join-Path $taskRoot 'export')
if ($LASTEXITCODE -ne 0) { throw 'FBX export failed.' }
foreach ($name in @('5AT_loco.fbx','5AT_tender.fbx')) {
    Copy-Item -LiteralPath (Join-Path $taskRoot ('export/' + $name)) -Destination (Join-Path $taskRoot ('PROTO 5AT/Assets/5AT/Models/' + $name))
}
Write-Output 'Exported FBX models. Existing Unity .meta files were retained. Review/repack UV mapping after topology changes before building.'
''')
 write('tools/requirements-source.txt','numpy\nPillow\n')
 write('.gitignore','Library/\nTemp/\nLogs/\nUserSettings/\nobj/\nbuild_out/\n__pycache__/\n*.pyc\n*.blend1\n*.blend2\n*.zip\n')
 ccl=Path('B:/LLW CONVERT/reference/ccl-3.1.9')
 for source,target in [(ccl/'LICENSE','Third Party/CCL-MIT-LICENSE.txt'),(ccl/'CCL.Types/JSONObject/LICENSE.md','Third Party/JSONObject-LICENSE.md')]:
  target=DEST/target;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
 write('Third Party/README.txt','The CarCreator authoring toolkit contains CCL.Creator.dll, CCL.Types.dll and DVLangHelper.Data.dll, supplied with the existing CCL creation package. CCL is by Katherine Fox and contributors (original project by Freznosis); retain the included MIT notices. DVLangHelper.Data is the translation helper dependency, not original 5AT code. No game assemblies, game-extracted audio, CCL importer/runtime DLL, or installed gameplay mods are included. This copy does not assign a new licence to James Taplin\'s 5AT model, artwork or first-party source; sharing permissions remain his choice.\n')
 write('START HERE.md','''# Wardale 5AT — human contributor source, 0.9.5

This is an editable source copy, not an installable game mod. It corresponds to the 0.9.5 build installed on 14 October 2026. James Taplin directed and tested the project, with substantial modelling and implementation assistance from Claude and OpenAI Codex. All model/texture work below is in this copy; the original working folder and installed mod were not changed while preparing it.

## Where to start

| You want to… | Open or edit |
|---|---|
| Inspect the complete current vehicle and hookups | `PROTO 5AT` in Unity **2019.4.40f1**, then the engine/tender scenes under `Assets/_CCL_CARS/PROTO 5AT` and `Assets/_CCL_CARS/PROTO 5AT tender` |
| Edit the full-detail Blender mesh and running-gear animation | `renders/textured_current/5AT_running_gear.blend` |
| Inspect authored controls and their metadata | `renders/finish_v1/5AT_running_gear.blend`, alongside `controls.json` and `tender.json` |
| Inspect the exported LOD geometry | `renders/lod_current/5AT_running_gear.blend` and its `lod_manifest.json` |
| Paint the current layout | `Paint Kit UV2/START HERE.txt`, with separate engine, tender and cab sheets, 2K/4K wire overlays and 4K starter maps |
| Preview the shipped UV layout in another 3D application | `Paint Kit UV2/3D Preview/5AT_paint_reference_uv2.obj` and adjacent MTL/PNG files (static, not animated) |
| Change controls, physics, materials or generated fittings | `unity_src/Editor/*.cs` — the authoritative authoring code |
| Change shaders | `unity_src/Shaders/` |

Use Blender **5.2.2** or a compatible later version. These are metre-scale objects: Blender X right/Y forward/Z up, exported to Unity X right/Y up/Z forward. Keep object names, pivots, animation ranges and hierarchy when making a small change: scripts and control metadata refer to them.

## Important: Blender is only one stage

The finished game geometry also contains Unity-generated corrections/fittings. The supplied Unity prefabs and `Assets/5AT/Generated` mesh assets preserve those results, including the final bored valve-chest casings, cab fittings and UV remapping. A raw Blender/FBX export alone does not reproduce the complete installed locomotive.

“UV2” means **layout version 2**, not Unity's secondary UV channel. `Proto5ATUvLayout2.cs` writes the current layout into `Mesh.uv` after import. The Blender/FBX stages retain the earlier authored coordinates; the current Unity meshes and the paint-kit OBJ show the final paint layout. Keep `textures/uv_layout2/uv2_map.bin`. Changing topology means rebuilding this mapping and repainting affected maps, rather than blindly reusing it. The packer is `tools/uv2/pack.py`, using the source UV dump emitted by the build.

The three small Blender stage files have different jobs; they are not rollback copies. The original procedural checkpoint generator was deliberately omitted: regenerating an early base would lose later model work. Retained Python files support export, LOD generation, texture baking, instrument art and UV packing/preview. They are not required to install the finished game mod.

## Unity editing and building

1. Open the supplied `PROTO 5AT` folder in Unity 2019.4.40f1. Allow Unity to import assets and restore its registry packages. The required CCL authoring toolkit is under `Assets/CarCreator`; keep its files and all `.meta` files. Use the matching CCL 3.1.9 creation/runtime versions for this baseline.
2. Inspect the current scenes/prefabs before changing anything. The game-facing names are Wardale 5AT and Wardale 5AT Tender, but the authoring folders and canonical IDs remain `PROTO5AT` and `PROTO5AT_tender`.
3. Make persistent system edits in `unity_src/Editor`, not just the mirrored `Assets/5AT/Editor`. The build copies that source into Unity. Generated prefabs are recreated by a scripted build, so hand-edits to generated output must be reproduced in the authoring code to survive rebuilding.
4. For model edits, update the intended Blender stage, regenerate LODs as needed, and export using `unity_src/ExportModel.ps1`. It replaces the two FBX files while retaining their Unity import metadata. This does not automatically regenerate UV layout 2 or rewrite control placement metadata.
5. Close the Unity Editor for this source copy. From PowerShell in the source root, run:

```powershell
./unity_src/Build.ps1 -UnityPath 'C:/your/Unity/Editor/Unity.exe' -BlenderPath 'C:/your/Blender/blender.exe'
```

For exporting an edited textured model plus regenerated LODs:

```powershell
./unity_src/ExportModel.ps1 -BlenderPath 'C:/your/Blender/blender.exe' -RegenerateLods
```

`Build.ps1` follows the existing builder, uses paths relative to this source root, requires the current UV map, and writes a newly named folder under `build_out`. It does **not** install anything into your game. Read `validation.txt` and `build_report.txt` before using the result. The original Personal-licence workflow uses the windowed Editor with `-executeMethod`; batch mode was not used.

Only install/test a resulting vehicle in your own Derail Valley installation with CCL and Custom Licenses. The separate Wardale Brakes/livery packs are not part of this source. Optional native diagnostics in the C# files still contain the original developer's game paths and require adjustment plus your own legally installed game assemblies; the normal bundle builder does not ship those assemblies.

For ordinary Python UV tools, install `numpy` and `Pillow` from `tools/requirements-source.txt`. Scripts importing `bpy` run inside Blender. Instrument regeneration uses Windows Arial fonts; adjust those paths on other platforms. Existing maps/templates need no Python installation.

## What is intentionally absent

No `Library`, editor logs, cache folders, backups, probe projects, past builds/releases, installer scripts, session histories, decompiled game code, giant bake intermediates or nested archives. Unity recreates its own cache. Baked maps, material assets, generated meshes and LOD manifests are included because they are actual inputs/results needed to inspect and rebuild this model, rather than installable releases.

The reference HDRI used for old renders is replaced by a neutral preview world in these sharing copies; model geometry, UVs, transforms and animation are preserved. Blender texture paths are relative to this source folder.

`Documentation/CURRENT_STATE.md` records the latest implementation and remaining acceptance checks. `SOURCE_MANIFEST.json` lists file hashes. The adjacent source ZIP contains this one folder directly, with no ZIP inside it. No new licence was imposed on the first-party project; contact James for redistribution/reuse permissions beyond the sharing he authorizes.

## Validation scope

The original 0.9.5 build passed 1,852 authoring checks, 270 isolated native primer checks and its protected-asset audit. Preparing this copy verifies file hashes, Unity GUID dependency closure, archive contents and Blender portability/preservation. A new build from an empty Unity cache on another machine has not been claimed as tested.
''')
 write('Documentation/CURRENT_STATE.md','''# Current contributor baseline

Version 0.9.5, 14 October 2026. Separate oil-fired locomotive and tender; one canonical variant per vehicle. Native CCL configuration; Custom Licenses supplies the career licence. No auxiliary runtime patch DLL is shipped.

The existing backhead prime/ignite button and F4 Light Fire fill/top up the established burner buffer (3.643 L maximum) and ignite. MAIN and stored charge are required. Tender master shut/disconnected blocks fuel and ignition, including with residual buffer fuel, but a powered press retains a momentary 150 W electrical load regardless of generator state. 150 W is a gameplay approximation, not a sourced 5AT electrical rating. F4 Shovel retains a separate inherited 0.6 L manual transfer and is unnecessary for a combined start. Normal oil feed, atomiser, draught, thermal calibration and eight-second burner buffer remain as before.

0.9.4 built-in paint compatibility data for Skin Manager is produced by `Proto5ATBuiltinSkinData.cs` after export. The same native DVRT, DVRT_New and Null themes and vehicle IDs are retained; external openable panel material mappings must remain intact.

The final upper valve-chest casing per side is a Unity-generated aligned/bored mesh; do not replace it with doubled raw shells. Running-gear geometry/animation were intentionally retained. Fresh tender fuel masters start shut; saved states remain. MAIN-powered FUEL CUT reports a shut/disconnected supply. Separate light gates prevent unpowered ceiling glow.

For review, inspect the source classes directly: `Proto5ATBuild`, `Proto5ATOil`, `Proto5ATPrimer`, `Proto5ATPhysics`, `Proto5ATElectrics`, `Proto5ATNativePower`, `Proto5ATValveCasings`, `Proto5ATUvLayout2`, `Proto5ATBaseLiveries` and `Proto5ATBuiltinSkinData`. There is no compiled first-party runtime DLL.

Next live checks: cold start using only the physical combined button; closed tender supply with generator off/on; closed supply with residual buffer fuel; MAIN-off/flat-bank rejection; normal feed and no extra transfer after a press. Built-in dirty/clean/primer repainting on openables, damage/repair, saves and final career acceptance also remain to be recorded where not already reported. Public Nexus release has not been claimed as completed.

The engineering targets/calibration are expressed in `Proto5ATPhysics.cs` with comments and native simulator references. Historical dimensional proposals/session reports were deliberately omitted so they cannot override the actual current model and configuration.
''')
 (PARENT/'copied_inputs.json').write_text(json.dumps({'copied_files':copied,'original_blend_hashes':{p:sha(ROOT/p) for p in copied if p.endswith('.blend')}},indent=2)+'\n')
 print('Prepared contributor inputs:',len(copied),'files. Relativize Blender copies, then finalize.')
else:
 assert DEST.is_dir()
 files=sorted(p for p in DEST.rglob('*') if p.is_file());assert not any(forbidden(p.relative_to(DEST)) for p in files)
 for p in files:
  if p.suffix=='.dll':assert p.name in ['CCL.Creator.dll','CCL.Types.dll','DVLangHelper.Data.dll']
 copied_data=json.loads((PARENT/'copied_inputs.json').read_text())
 for relative in copied_data['copied_files']:
  if relative.endswith('.blend'):continue
  assert sha(DEST/relative)==sha(ROOT/relative),relative
 assert all(sha(ROOT/p)==h for p,h in copied_data['original_blend_hashes'].items())
 records=[{'path':p.relative_to(DEST).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files]
 (DEST/'SOURCE_MANIFEST.json').write_text(json.dumps({'version':'0.9.5','date':'2026-10-14','files':records,'modified_source_copies':'Three Blender files: relative image paths and neutral preview world only; geometry/UV/animation summary verified.'},indent=2)+'\n')
 archive=PARENT/'Wardale-5AT-0.9.5-Source.zip'
 files=sorted(p for p in DEST.rglob('*') if p.is_file())
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in files:z.write(p,DEST.name+'/'+p.relative_to(DEST).as_posix())
 with zipfile.ZipFile(archive) as z:
  assert len(z.infolist())==len(files)
  assert not any(Path(x.filename).suffix.lower() in ['.zip','.7z','.rar','.unitypackage'] for x in z.infolist())
  for p in files:assert hashlib.sha256(z.read(DEST.name+'/'+p.relative_to(DEST).as_posix())).hexdigest()==sha(p)
 receipt={'version':'0.9.5','source_folder':str(DEST),'files':len(files),'uncompressed_bytes':sum(p.stat().st_size for p in files),'archive_bytes':archive.stat().st_size,'archive_sha256':sha(archive),'original_inputs_preserved':True,'nested_archives':0,'full_clean_unity_rebuild_performed':False}
 (PARENT/'source_share_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
