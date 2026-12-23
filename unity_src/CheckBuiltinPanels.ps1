param([string]$OutputName='cp61_native_panel_paint\fixture')
$ErrorActionPreference='Stop'
$panelRoot=Split-Path $PSScriptRoot -Parent
$panelProject=Join-Path $panelRoot 'PROTO 5AT'
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object {$_.CommandLine -and $_.CommandLine.Contains($panelProject)}) { throw '5AT Editor already open.' }
$env:PROTO_CHECK_OUT=[IO.Path]::GetFullPath((Join-Path (Join-Path $panelRoot 'reference') $OutputName))
if(-not $env:PROTO_CHECK_OUT.StartsWith($panelRoot+'\reference\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Invalid fixture output.' }
New-Item -ItemType Directory -Force -Path $env:PROTO_CHECK_OUT | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $panelProject 'Assets\5AT\Editor')
$panelArgs='-projectPath "'+$panelProject+'" -executeMethod Proto5ATBuild.CheckBuiltinPanels -logFile "'+(Join-Path $env:PROTO_CHECK_OUT 'unity.log')+'"'
$panelProc=Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $panelArgs -WindowStyle Hidden -PassThru
$panelProc.WaitForExit()
Get-Content -LiteralPath (Join-Path $env:PROTO_CHECK_OUT 'checks.txt') -Tail 12
if($panelProc.ExitCode -ne 0) { throw 'Panel fixture failed; inspect evidence.' }
