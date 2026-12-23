param(
    [ValidateSet('Transitions','Glass','Sounds','Visual')][string]$Mode='Transitions',
    [string]$Bundle='B:\GitHub repo\ccl_5AT\build_out\release092_native_states_final\Wardale 5AT\ccl_bundle'
)
$ErrorActionPreference='Stop'
$protoFeatureRoot=Split-Path $PSScriptRoot -Parent
$protoFeatureProject=Join-Path $protoFeatureRoot 'PROTO 5AT'
$protoFeatureEditors=Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($protoFeatureProject) }
if($protoFeatureEditors){throw 'Close the 5AT project Editor before running the isolated feature fixture.'}
if(-not(Test-Path -LiteralPath $Bundle)){throw 'Candidate bundle missing.'}
$protoFeatureOutput=Join-Path $protoFeatureRoot ('build_out\release092_native_states_final\checks\'+$Mode)
New-Item -ItemType Directory -Path $protoFeatureOutput -Force | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $protoFeatureProject 'Assets\5AT\Editor')
$env:PROTO_REVIEW_BUNDLE=$Bundle
$env:PROTO_CHECK_OUT=$protoFeatureOutput
$env:PROTO_SOUND_CHECK_OUT=$protoFeatureOutput
$env:PROTO_DAMAGE_BUNDLE=$Bundle
$env:PROTO_DAMAGE_REPORT=Join-Path $protoFeatureOutput 'native-glass-checks.txt'
$protoFeatureMethod=@{Transitions='CheckNativeStateHandlerTransitions';Glass='RunExplosionGlassChecks';Sounds='CheckControlSounds';Visual='ReviewNativeStates'}[$Mode]
$protoFeatureLog=Join-Path $protoFeatureOutput 'unity.log'
$protoFeatureArgs='-projectPath "'+$protoFeatureProject+'" -executeMethod Proto5ATBuild.'+$protoFeatureMethod+' -logFile "'+$protoFeatureLog+'"'
$protoFeatureProcess=Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $protoFeatureArgs -WindowStyle Hidden -PassThru
$protoFeatureProcess.WaitForExit()
if($protoFeatureProcess.ExitCode -ne 0){throw "Native feature fixture failed ($Mode); inspect $protoFeatureOutput"}
if(Select-String -LiteralPath $protoFeatureLog -Pattern 'error CS\d+|scripts have compile errors' -Quiet){throw 'Feature fixture compilation failed.'}
Write-Output "Completed $Mode at $protoFeatureOutput; no game deployment."
