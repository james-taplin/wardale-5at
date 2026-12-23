param([string]$OutputName='cp45_nose_baseline',[string]$Bundle='')
$ErrorActionPreference='Stop'
$protoRoot=Split-Path $PSScriptRoot -Parent
$protoProject=Join-Path $protoRoot 'PROTO 5AT'
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'"|Where-Object{$_.CommandLine -and $_.CommandLine.Contains($protoProject)}){throw 'Close the project Editor first.'}
$protoOutput=[IO.Path]::GetFullPath((Join-Path (Join-Path $protoRoot 'renders') $OutputName))
if(-not $protoOutput.StartsWith($protoRoot+'\renders\')){throw 'Invalid output path.'}
New-Item -ItemType Directory -Path $protoOutput -Force | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $protoProject 'Assets\5AT\Editor')
$env:PROTO_CHECK_OUT=$protoOutput
$env:PROTO_REVIEW_BUNDLE=$Bundle
$protoArgs='-projectPath "'+$protoProject+'" -executeMethod Proto5ATBuild.ReviewNose -logFile "'+(Join-Path $protoOutput 'unity-review.log')+'"'
$protoProcess=Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $protoArgs -WindowStyle Hidden -PassThru
$protoProcess.WaitForExit()
if($protoProcess.ExitCode-ne 0){throw 'Nose review failed; inspect output.'}
Write-Output "Nose diagnostic renders: $protoOutput"
