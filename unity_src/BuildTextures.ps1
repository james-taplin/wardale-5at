param([string]$OutputName = 'test9_textures', [switch]$ReuseBake, [switch]$Reunwrap)
$ErrorActionPreference = 'Stop'
$p5atRoot = Split-Path $PSScriptRoot -Parent
$p5atProject = Join-Path $p5atRoot 'PROTO 5AT'
if ((Test-Path -LiteralPath (Join-Path $p5atRoot 'Paint Kit\layout_lock.json')) -and -not $ReuseBake -and -not $Reunwrap) {
    throw 'Published paint UVs are locked. Use -ReuseBake to rebuild existing UVs. -Reunwrap intentionally invalidates painted skins and requires publishing a new kit.'
}
$p5atEditors = Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($p5atProject) }
if ($p5atEditors) { throw 'Close the PROTO 5AT Editor before generating textured assets.' }
$p5atBlender = 'B:\SteamLibrary\steamapps\common\Blender\blender.exe'
if (-not $ReuseBake) {
    & $p5atBlender -b (Join-Path $p5atRoot 'renders\finish_v1\5AT_running_gear.blend') --python-exit-code 1 -P (Join-Path $p5atRoot 'blender\texture_model.py') -- $p5atRoot
    if ($LASTEXITCODE -ne 0) { throw 'Surface bake failed.' }
    & 'C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' (Join-Path $p5atRoot 'blender\instrument_art.py') $p5atRoot
    if ($LASTEXITCODE -ne 0) { throw 'Instrument artwork failed.' }
    & $p5atBlender -b (Join-Path $p5atRoot 'renders\textured_current\5AT_running_gear.blend') --python-exit-code 1 -P (Join-Path $p5atRoot 'blender\instrument_meshes.py') -- $p5atRoot
    if ($LASTEXITCODE -ne 0) { throw 'Instrument geometry failed.' }
}
& $p5atBlender -b (Join-Path $p5atRoot 'renders\textured_current\5AT_running_gear.blend') --python-exit-code 1 -P (Join-Path $p5atRoot 'blender\check_texture_uvs.py') -- $p5atRoot
if ($LASTEXITCODE -ne 0) { throw 'UV validation failed.' }
& $p5atBlender -b (Join-Path $p5atRoot 'renders\textured_current\5AT_running_gear.blend') --python-exit-code 1 -P (Join-Path $p5atRoot 'blender\lod.py') -- (Join-Path $p5atRoot 'renders\lod_current')
if ($LASTEXITCODE -ne 0) { throw 'LOD generation failed.' }
& $p5atBlender -b (Join-Path $p5atRoot 'renders\lod_current\5AT_running_gear.blend') --python-exit-code 1 -P (Join-Path $p5atRoot 'blender\export_fbx.py') -- (Join-Path $p5atRoot 'export')
if ($LASTEXITCODE -ne 0) { throw 'Textured FBX export failed.' }
Copy-Item -LiteralPath (Join-Path $p5atRoot 'export\5AT_loco.fbx'),(Join-Path $p5atRoot 'export\5AT_tender.fbx') -Destination (Join-Path $p5atProject 'Assets\5AT\Models')
New-Item -ItemType Directory -Force -Path (Join-Path $p5atProject 'Assets\5AT\Textures') | Out-Null
Copy-Item -Path (Join-Path $p5atRoot 'textures\*.png') -Destination (Join-Path $p5atProject 'Assets\5AT\Textures')
& (Join-Path $PSScriptRoot 'Build.ps1') -OutputName $OutputName
