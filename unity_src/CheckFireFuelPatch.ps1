param([string]$OutputName='cp46_fire_fuel_patch',[string]$Bundle)
$ErrorActionPreference='Stop'
$protoRoot=Split-Path $PSScriptRoot -Parent
$protoProject=Join-Path $protoRoot 'PROTO 5AT'
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'"|Where-Object{$_.CommandLine -and $_.CommandLine.Contains($protoProject)}){throw 'Close the project Editor first.'}
$protoOutput=[IO.Path]::GetFullPath((Join-Path (Join-Path $protoRoot 'renders') $OutputName))
if(-not $protoOutput.StartsWith($protoRoot+'\renders\')){throw 'Invalid output path.'}
if(-not(Test-Path -LiteralPath $Bundle)){throw 'An exported CCL bundle is required.'}
New-Item -ItemType Directory -Path $protoOutput -Force | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $protoProject 'Assets\5AT\Editor')
$env:PROTO_CHECK_OUT=$protoOutput
$env:PROTO_REVIEW_BUNDLE=$Bundle
$protoLog=Join-Path $protoOutput 'unity-check.log'
$protoArgs='-projectPath "'+$protoProject+'" -executeMethod Proto5ATBuild.CheckFireFuelPatch -logFile "'+$protoLog+'"'
$protoProcess=Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $protoArgs -WindowStyle Hidden -PassThru
$protoProcess.WaitForExit()
if($protoProcess.ExitCode-ne 0 -or (Select-String -LiteralPath $protoLog -Pattern 'error CS\d+|Unexpected state:|Can.t find Indicator|Write attempted, but not allowed' -Quiet)){throw 'Fire/fuel patch check failed; inspect output.'}
$protoReport=Get-Content -Raw -LiteralPath (Join-Path $protoOutput 'checks.txt')
if($protoReport-notmatch 'exit code: 0' -or $protoReport-match '(?m)^FAIL '){throw 'Native checks did not pass.'}
Write-Output $protoReport
