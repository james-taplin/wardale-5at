param([string]$OutputName='cp67_access_safety\baseline',[switch]$Fixed)
$ErrorActionPreference='Stop'
$accessRoot=Split-Path $PSScriptRoot -Parent
$accessProject=Join-Path $accessRoot 'PROTO 5AT'
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object {$_.CommandLine -and $_.CommandLine.Contains($accessProject)}) { throw '5AT Editor already open.' }
$env:PROTO_CHECK_OUT=[IO.Path]::GetFullPath((Join-Path (Join-Path $accessRoot 'reference') $OutputName))
if(-not $env:PROTO_CHECK_OUT.StartsWith($accessRoot+'\reference\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Invalid fixture output.' }
$env:PROTO_ACCESS_FIXED=if($Fixed){'1'}else{'0'}
New-Item -ItemType Directory -Force -Path $env:PROTO_CHECK_OUT | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $accessProject 'Assets\5AT\Editor')
$accessArgs='-projectPath "'+$accessProject+'" -executeMethod Proto5ATBuild.CheckAccessSafety -logFile "'+(Join-Path $env:PROTO_CHECK_OUT 'unity.log')+'"'
$accessProc=Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $accessArgs -WindowStyle Hidden -PassThru
$accessProc.WaitForExit()
if(Test-Path -LiteralPath (Join-Path $env:PROTO_CHECK_OUT 'checks.txt')) { Get-Content -LiteralPath (Join-Path $env:PROTO_CHECK_OUT 'checks.txt') -Tail 24 }
if($accessProc.ExitCode -ne 0) { throw 'Access fixture failed; inspect retained evidence.' }
