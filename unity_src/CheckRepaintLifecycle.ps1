param(
    [Parameter(Mandatory=$true)][string]$CompatibilityPath,
    [string]$BaselinePath='B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT',
    [string]$OutputName='cp65_repaint_lifecycle\fixture'
)
$ErrorActionPreference='Stop'
$repaintRoot=Split-Path $PSScriptRoot -Parent
$repaintProject=Join-Path $repaintRoot 'PROTO 5AT'
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object {$_.CommandLine -and $_.CommandLine.Contains($repaintProject)}) { throw '5AT Editor already open.' }
$env:PROTO_CHECK_OUT=[IO.Path]::GetFullPath((Join-Path (Join-Path $repaintRoot 'reference') $OutputName))
if(-not $env:PROTO_CHECK_OUT.StartsWith($repaintRoot+'\reference\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Invalid fixture output.' }
$env:PROTO_SKIN_COMPAT_PATH=(Resolve-Path -LiteralPath $CompatibilityPath).Path
$env:PROTO_SKIN_BASELINE_PATH=(Resolve-Path -LiteralPath $BaselinePath).Path
if((Get-ChildItem -LiteralPath $env:PROTO_SKIN_BASELINE_PATH -Recurse -Filter skin.json -File).Count -ne 6) { throw 'Expected six baseline embedded definitions.' }
New-Item -ItemType Directory -Force -Path $env:PROTO_CHECK_OUT | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $repaintProject 'Assets\5AT\Editor')
$repaintArgs='-projectPath "'+$repaintProject+'" -executeMethod Proto5ATBuild.CheckBuiltinPanels -logFile "'+(Join-Path $env:PROTO_CHECK_OUT 'unity.log')+'"'
try {
    $repaintProc=Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $repaintArgs -WindowStyle Hidden -PassThru
    $repaintProc.WaitForExit()
    if(Test-Path -LiteralPath (Join-Path $env:PROTO_CHECK_OUT 'checks.txt')) { Get-Content -LiteralPath (Join-Path $env:PROTO_CHECK_OUT 'checks.txt') -Tail 15 }
    if($repaintProc.ExitCode -ne 0) { throw 'Repaint lifecycle fixture failed; inspect retained evidence.' }
} finally {
    Remove-Item Env:PROTO_SKIN_COMPAT_PATH -ErrorAction SilentlyContinue
    Remove-Item Env:PROTO_SKIN_BASELINE_PATH -ErrorAction SilentlyContinue
}
