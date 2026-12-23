param([string]$OutputName='cp50_rear_door_final',[switch]$Baseline)
$ErrorActionPreference='Stop'
$wardaleRoot=Split-Path $PSScriptRoot -Parent
$wardaleProject=Join-Path $wardaleRoot 'PROTO 5AT'
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'"|Where-Object{$_.CommandLine -and $_.CommandLine.Contains($wardaleProject)}){throw 'Close the project Editor first.'}
$wardaleOutput=[IO.Path]::GetFullPath((Join-Path (Join-Path $wardaleRoot 'renders') $OutputName))
if(-not $wardaleOutput.StartsWith($wardaleRoot+'\renders\',[StringComparison]::OrdinalIgnoreCase)){throw 'Invalid output path.'}
New-Item -ItemType Directory -Path $wardaleOutput -Force|Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $wardaleProject 'Assets\5AT\Editor')
$env:PROTO_CHECK_OUT=$wardaleOutput
$env:PROTO_REAR_DOOR_BASELINE=if($Baseline){'1'}else{'0'}
$wardaleLog=Join-Path $wardaleOutput 'unity-review.log'
$wardaleArgs='-projectPath "'+$wardaleProject+'" -executeMethod Proto5ATBuild.ReviewRearDoor -logFile "'+$wardaleLog+'"'
$wardaleProcess=Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $wardaleArgs -WindowStyle Hidden -PassThru
$wardaleProcess.WaitForExit()
if($wardaleProcess.ExitCode-ne 0-or(Select-String -LiteralPath $wardaleLog -Pattern 'error CS\d+|scripts have compile errors' -Quiet)){throw "Rear door review failed; inspect $wardaleLog"}
Get-Content -LiteralPath (Join-Path $wardaleOutput 'checks.txt')
