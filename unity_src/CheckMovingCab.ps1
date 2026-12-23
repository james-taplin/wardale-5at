param([string]$OutputName='cp70_release097\motion096',[string]$Bundle='build_out\release096_access_safety\Wardale 5AT\ccl_bundle')
$ErrorActionPreference='Stop'
$motionRoot=Split-Path $PSScriptRoot -Parent
$motionProject=Join-Path $motionRoot 'PROTO 5AT'
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object {$_.CommandLine -and $_.CommandLine.Contains($motionProject)}){throw '5AT Editor already open.'}
$env:PROTO_CHECK_OUT=[IO.Path]::GetFullPath((Join-Path (Join-Path $motionRoot 'reference') $OutputName))
if(-not $env:PROTO_CHECK_OUT.StartsWith($motionRoot+'\reference\',[StringComparison]::OrdinalIgnoreCase)){throw 'Invalid output path.'}
$env:PROTO_MOTION_BUNDLE=[IO.Path]::GetFullPath((Join-Path $motionRoot $Bundle))
New-Item -ItemType Directory -Force -Path $env:PROTO_CHECK_OUT | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $motionProject 'Assets\5AT\Editor')
$motionArgs='-projectPath "'+$motionProject+'" -executeMethod Proto5ATBuild.CheckMovingCab -logFile "'+(Join-Path $env:PROTO_CHECK_OUT 'unity.log')+'"'
$motionProcess=Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $motionArgs -WindowStyle Hidden -PassThru
$motionProcess.WaitForExit()
if(Test-Path -LiteralPath (Join-Path $env:PROTO_CHECK_OUT 'moving-cab.txt')){Get-Content -LiteralPath (Join-Path $env:PROTO_CHECK_OUT 'moving-cab.txt') -Tail 12}
if($motionProcess.ExitCode -ne 0){throw 'Moving-cab fixture failed; evidence retained.'}
