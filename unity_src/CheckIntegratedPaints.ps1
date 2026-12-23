param([string]$OutputName='cp70_release097\integrated_loader_native')
$ErrorActionPreference='Stop'
$paintCheckRoot=Split-Path $PSScriptRoot -Parent
$paintCheckProject=Join-Path $paintCheckRoot 'PROTO 5AT'
$paintCheckOut=[IO.Path]::GetFullPath((Join-Path (Join-Path $paintCheckRoot 'reference') $OutputName))
if(-not $paintCheckOut.StartsWith($paintCheckRoot+'\reference\',[StringComparison]::OrdinalIgnoreCase)){throw 'Invalid output path.'}
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object {$_.CommandLine -and $_.CommandLine.Contains($paintCheckProject)}){throw '5AT Editor open'}
New-Item -ItemType Directory -Force -Path $paintCheckOut | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $paintCheckProject 'Assets\5AT\Editor')
$env:PROTO_CHECK_OUT=$paintCheckOut
$paintCheckArgs='-projectPath "'+$paintCheckProject+'" -executeMethod Proto5ATIntegratedPaintChecks.Run -logFile "'+(Join-Path $paintCheckOut 'unity.log')+'"'
$paintCheckProcess=Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $paintCheckArgs -WindowStyle Hidden -PassThru
$paintCheckProcess.WaitForExit()
if(Test-Path -LiteralPath (Join-Path $paintCheckOut 'integrated-paints.txt')){Get-Content -LiteralPath (Join-Path $paintCheckOut 'integrated-paints.txt') -Tail 15}
if($paintCheckProcess.ExitCode -ne 0){throw 'Integrated loader fixture failed; retained logs'}
