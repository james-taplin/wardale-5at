param([string]$OutputName='cp43_cab_motion',[switch]$Baseline)
$ErrorActionPreference='Stop'
$protoRoot=Split-Path $PSScriptRoot -Parent
$protoProject=Join-Path $protoRoot 'PROTO 5AT'
if (Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object {$_.CommandLine.Contains($protoProject)}) {throw 'Close the project Editor first.'}
$protoOutput=[IO.Path]::GetFullPath((Join-Path (Join-Path $protoRoot 'build_out') $OutputName))
if(-not $protoOutput.StartsWith($protoRoot+'\build_out\')){throw 'Invalid output path.'}
New-Item -ItemType Directory -Path $protoOutput -Force | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $protoProject 'Assets\5AT\Editor')
$env:PROTO_CHECK_OUT=$protoOutput
$env:PROTO_BASELINE=if($Baseline){'1'}else{'0'}
$protoArgs='-projectPath "'+$protoProject+'" -executeMethod Proto5ATBuild.CheckCabMotion -logFile "'+(Join-Path $protoOutput 'unity-check.log')+'"'
$protoProcess=Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $protoArgs -WindowStyle Hidden -PassThru
$protoProcess.WaitForExit()
if($protoProcess.ExitCode-ne 0){throw 'Cab motion checks failed.'}
Get-Content -LiteralPath (Join-Path $protoOutput 'checks.txt')
