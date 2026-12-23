param([string]$OutputName='cp47_single_vehicle_entries',[Parameter(Mandatory=$true)][string]$Bundle)
$ErrorActionPreference='Stop'
$wardaleRoot=Split-Path $PSScriptRoot -Parent
$wardaleProject=Join-Path $wardaleRoot 'PROTO 5AT'
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'"|Where-Object{$_.CommandLine -and $_.CommandLine.Contains($wardaleProject)}){throw 'Close the 5AT editor before native checks.'}
$wardaleOutput=[IO.Path]::GetFullPath((Join-Path (Join-Path $wardaleRoot 'build_out') $OutputName))
if(-not $wardaleOutput.StartsWith($wardaleRoot+'\build_out\',[StringComparison]::OrdinalIgnoreCase)){throw 'Invalid output path.'}
New-Item -ItemType Directory -Path $wardaleOutput -Force | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $wardaleProject 'Assets\5AT\Editor')
$env:PROTO_CHECK_OUT=$wardaleOutput
$env:PROTO_REVIEW_BUNDLE=$Bundle
$wardaleLog=Join-Path $wardaleOutput 'unity-check.log'
$wardaleArgs='-projectPath "'+$wardaleProject+'" -executeMethod Proto5ATBuild.CheckSingleVehicleEntries -logFile "'+$wardaleLog+'"'
$wardaleProcess=Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $wardaleArgs -WindowStyle Hidden -PassThru
$wardaleProcess.WaitForExit()
if($wardaleProcess.ExitCode-ne 0 -or (Select-String -LiteralPath $wardaleLog -Pattern 'error CS\d+|scripts have compile errors' -Quiet)){throw "Native single-vehicle checks failed; inspect $wardaleLog"}
$wardaleReport=Get-Content -Raw -LiteralPath (Join-Path $wardaleOutput 'checks.txt')
if($wardaleReport-notmatch 'exit code: 0' -or $wardaleReport-match '(?m)^FAIL '){throw 'Native single-vehicle checks did not pass.'}
Write-Output $wardaleReport
