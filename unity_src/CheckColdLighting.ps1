param([string]$OutputName='cp59_cold_lighting',[switch]$Baseline)
$ErrorActionPreference='Stop'
$coldRoot=Split-Path $PSScriptRoot -Parent
$coldProject=Join-Path $coldRoot 'PROTO 5AT'
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object {$_.CommandLine -and $_.CommandLine.Contains($coldProject)}) { throw 'Close the 5AT project Editor first.' }
$coldOutput=[IO.Path]::GetFullPath((Join-Path (Join-Path $coldRoot 'renders') $OutputName))
if(-not $coldOutput.StartsWith($coldRoot+'\renders\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Invalid fixture output path.' }
New-Item -ItemType Directory -Force -Path $coldOutput | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $coldProject 'Assets\5AT\Editor')
$env:PROTO_CHECK_OUT=$coldOutput
$env:PROTO_BASELINE=if($Baseline){'1'}else{'0'}
$coldLog=Join-Path $coldOutput 'unity.log'
$coldArgs='-projectPath "'+$coldProject+'" -executeMethod Proto5ATBuild.CheckColdCabLighting -logFile "'+$coldLog+'"'
$coldProcess=Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $coldArgs -WindowStyle Hidden -PassThru
$coldProcess.WaitForExit()
if($coldProcess.ExitCode -ne 0 -or (Select-String -LiteralPath $coldLog -Pattern 'error CS\d+|scripts have compile errors' -Quiet)) { throw "Cold-lighting fixture failed; inspect $coldLog" }
Get-Content -LiteralPath (Join-Path $coldOutput 'checks.txt')
