param(
    [ValidateSet('GlassAndMaterials','Destruction','ExplosionSkinReapply')][string]$Fixture,
    [string]$OutputName,
    [switch]$Baseline
)
$ErrorActionPreference = 'Stop'
$skinRoot = Split-Path $PSScriptRoot -Parent
$skinProject = Join-Path $skinRoot 'PROTO 5AT'
$skinReference = Join-Path $skinRoot 'reference'
$skinOutput = [IO.Path]::GetFullPath((Join-Path $skinReference $OutputName))
if (-not $skinOutput.StartsWith($skinReference + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Fixture output must be below reference.' }
if (Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($skinProject) }) { throw 'The 5AT Editor is already open.' }
New-Item -ItemType Directory -Path $skinOutput -Force | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $skinProject 'Assets\5AT\Editor')
Copy-Item -Path (Join-Path $PSScriptRoot 'Shaders\*.shader') -Destination (Join-Path $skinProject 'Assets\5AT\Shaders')
$env:PROTO_CHECK_OUT = $skinOutput
$env:PROTO_BASELINE_BUNDLE = Join-Path $skinRoot 'build_out\release095_physical_primer\Wardale 5AT\ccl_bundle'
$env:PROTO_DAMAGE_COMPARE_BASELINE = $(if ($Baseline) { '1' } else { '0' })
$env:PROTO_EXPECT_OCCLUSION_FIX = $(if ($Baseline) { '0' } else { '1' })
$env:PROTO_EXPECT_GLASS_FIX = $(if ($Baseline) { '0' } else { '1' })
$skinMethod = switch ($Fixture) {
    'Destruction' { 'CheckDestructionImportLifecycle' }
    'ExplosionSkinReapply' { 'CheckExplosionSkinReapply' }
    default { 'CheckGlassAndMaterialContracts' }
}
$skinLog = Join-Path $skinOutput 'unity.log'
$skinArgs = '-projectPath "' + $skinProject + '" -executeMethod Proto5ATBuild.' + $skinMethod + ' -logFile "' + $skinLog + '"'
$skinProcess = Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $skinArgs -WindowStyle Hidden -PassThru
$skinProcess.WaitForExit()
Get-ChildItem -LiteralPath $skinOutput -File | Select-Object Name,Length
if ($skinProcess.ExitCode -ne 0 -or (Select-String -LiteralPath $skinLog -Pattern 'error CS\d+|scripts have compile errors' -Quiet)) { throw "Fixture failed; inspect $skinLog" }
