param([Parameter(Mandatory=$true)][string]$Receipt,[Parameter(Mandatory=$true)][string]$Output,[string]$Views='cab_inside',[string]$Paint='DVRT_New',[string]$Method='ReviewAO100Pilot')
$ErrorActionPreference='Stop'
$polishRoot=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$polishProject=Join-Path $polishRoot 'PROTO 5AT'
$polishEditors=Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($polishProject) }
if ($polishEditors) { throw 'Project already open; single-writer guard.' }
if (Test-Path -LiteralPath $Output) { throw 'Refuse to overwrite review evidence.' }
$env:PROTO_AO_REVIEW_DIR=$Output
$env:PROTO_AO_RECEIPT=$Receipt
$env:PROTO_POLISH_CHECKS=$Output
$env:PROTO_AO_REVIEW128='1'
$env:PROTO_POLISH129='1'
$env:PROTO_AO_FULL='1'
$env:PROTO_AO_STUDIO='1'
$env:PROTO_AO_REVIEW_VIEWS=$Views
$env:PROTO_AO_PAINT=$Paint
$polishArgs='-projectPath "'+$polishProject+'" -executeMethod Proto5ATBuild.'+$Method+' -logFile "'+$Output+'.log"'
$polishProcess=Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $polishArgs -WindowStyle Hidden -PassThru
Write-Output ('Review process '+$polishProcess.Id+'; evidence '+$Output)


