param([string]$OutputName = 'latest')
# Reuses imported FBX geometry. Run the geometry export/import flow first after model changes.
$ErrorActionPreference = 'Stop'
$protoRoot = Split-Path $PSScriptRoot -Parent
$protoProject = Join-Path $protoRoot 'PROTO 5AT'
$protoOutputRoot = [IO.Path]::GetFullPath((Join-Path $protoRoot 'build_out'))
$protoOutput = [IO.Path]::GetFullPath((Join-Path $protoOutputRoot $OutputName))
if (-not $protoOutput.StartsWith($protoOutputRoot + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Output must be a child of build_out.' }
$protoEditors = Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($protoProject) }
if ($protoEditors) { throw 'Close the PROTO 5AT Unity Editor before rebuilding its generated car folders.' }
& (Join-Path $protoRoot 'runtime\Build.ps1')
& 'B:\SteamLibrary\steamapps\common\Blender\blender.exe' -b (Join-Path $protoRoot 'renders\finish_v1\5AT_running_gear.blend') -P (Join-Path $protoRoot 'blender\export_control_frames.py') -- $protoRoot
if ($LASTEXITCODE -ne 0) { throw 'Control-frame extraction failed.' }
& 'B:\SteamLibrary\steamapps\common\Blender\blender.exe' -b (Join-Path $protoRoot 'renders\finish_v1\5AT_running_gear.blend') -P (Join-Path $protoRoot 'blender\export_reach_rod_pose.py') -- $protoRoot
if ($LASTEXITCODE -ne 0) { throw 'Reach-rod pose extraction failed.' }
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $protoProject 'Assets\5AT\Editor')
$protoShaders = Join-Path $protoProject 'Assets\5AT\Shaders'
New-Item -ItemType Directory -Path $protoShaders -Force | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Shaders\*.shader') -Destination $protoShaders
$env:PROTO_OUT = $protoOutput
$protoLog = Join-Path $protoOutputRoot ('unity-build-' + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss') + '.log')
$protoArgs = '-projectPath "' + $protoProject + '" -executeMethod Proto5ATBuild.Build -logFile "' + $protoLog + '"'
$protoProcess = Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $protoArgs -WindowStyle Hidden -PassThru
$protoProcess.WaitForExit()
if ($protoProcess.ExitCode -ne 0 -or (Select-String -LiteralPath $protoLog -Pattern 'error CS\d+|scripts have compile errors' -Quiet)) { throw "Unity build failed; inspect $protoLog" }
if (-not (Test-Path -LiteralPath (Join-Path $protoOutput 'Wardale 5AT\ccl_bundle'))) { throw "Unity did not produce the expected bundle; inspect $protoLog" }
foreach ($protoDoc in @('README.txt', 'POWER_AND_PHYSICS.md', 'FEATURES.md', 'HYBRID_ELECTRICS.md')) {
    Copy-Item -LiteralPath (Join-Path $protoRoot $protoDoc) -Destination (Join-Path $protoOutput 'Wardale 5AT')
}
Write-Output "Built $protoOutput. Inspect validation.txt and build_report.txt; no game deployment was performed."
