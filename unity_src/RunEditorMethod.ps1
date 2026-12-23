param([Parameter(Mandatory)][string]$Method,[Parameter(Mandatory)][string]$OutputName)
# Run one read-only Proto5ATBuild editor method into renders/<OutputName>; no deployment.
$ErrorActionPreference='Stop'
$wardaleRoot=Split-Path $PSScriptRoot -Parent
$wardaleProject=Join-Path $wardaleRoot 'PROTO 5AT'
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'"|Where-Object{$_.CommandLine -and $_.CommandLine.Contains($wardaleProject)}){throw 'Close the project Editor first.'}
$wardaleOutput=[IO.Path]::GetFullPath((Join-Path (Join-Path $wardaleRoot 'renders') $OutputName))
New-Item -ItemType Directory -Path $wardaleOutput -Force|Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $wardaleProject 'Assets\5AT\Editor')
$env:PROTO_CHECK_OUT=$wardaleOutput
$wardaleLog=Join-Path $wardaleOutput 'unity.log'
$wardaleArgs='-projectPath "'+$wardaleProject+'" -executeMethod Proto5ATBuild.'+$Method+' -logFile "'+$wardaleLog+'"'
$wardaleProcess=Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $wardaleArgs -WindowStyle Hidden -PassThru
$wardaleProcess.WaitForExit()
if(Select-String -LiteralPath $wardaleLog -Pattern 'error CS\d+|scripts have compile errors' -Quiet){Select-String -LiteralPath $wardaleLog -Pattern 'error CS\d+'|Select-Object -First 5; throw "Compile failed; inspect $wardaleLog"}
"exit $($wardaleProcess.ExitCode); output $wardaleOutput"
