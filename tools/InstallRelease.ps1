param([string]$OutputName = 'test22_model_polish')
$ErrorActionPreference = 'Stop'
$protoRoot = Split-Path $PSScriptRoot -Parent
$protoBuildRoot = [IO.Path]::GetFullPath((Join-Path $protoRoot 'build_out'))
$protoCandidateRoot = [IO.Path]::GetFullPath((Join-Path $protoBuildRoot $OutputName))
if (-not $protoCandidateRoot.StartsWith($protoBuildRoot + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Candidate must be inside build_out.' }
$protoCandidate = Join-Path $protoCandidateRoot 'PROTO 5AT'
$protoGameRoot = 'B:\SteamLibrary\steamapps\common\Derail Valley'
$protoDestination = [IO.Path]::GetFullPath((Join-Path $protoGameRoot 'Mods\PROTO 5AT'))
if ($protoDestination -ne 'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT') { throw 'Unexpected installation target.' }
if (Get-CimInstance Win32_Process -Filter "Name='DerailValley.exe'") { throw 'Derail Valley is running. Close it before installing.' }
$protoFiles = @('ccl_bundle','ccl_bundle.manifest','Info.json','PROTO 5AT','PROTO 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md')
$protoActual = @(Get-ChildItem -LiteralPath $protoCandidate -File | Select-Object -ExpandProperty Name)
if ((($protoActual | Sort-Object) -join '|') -ne (($protoFiles | Sort-Object) -join '|')) { throw 'Candidate must contain exactly the nine expected files.' }
if (Get-ChildItem -LiteralPath $protoCandidate -Directory) { throw 'Unexpected nested pack directory.' }
$protoInfo = Get-Content -Raw -LiteralPath (Join-Path $protoCandidate 'Info.json') | ConvertFrom-Json
if ($protoInfo.Version -ne '0.1.21' -or $protoInfo.Requirements.Count -ne 1 -or $protoInfo.Requirements[0] -ne 'DVCustomCarLoader' -or $protoInfo.EntryMethod) { throw 'Unexpected release version/dependency/entry method.' }
foreach ($protoAuditName in @('fuel_indicators_export_audit.json','controls_fit_export_audit.json','firing_water_export_audit.json','export_audit.json','lights_buzzer_export_audit.json','model_polish_export_audit.json')) {
    $protoAudit = Get-Content -Raw -LiteralPath (Join-Path $protoCandidateRoot $protoAuditName) | ConvertFrom-Json
    if ($protoAudit.failures -ne 0) { throw "Failed export audit: $protoAuditName" }
    if ($protoAudit.bundle_sha256 -and $protoAudit.bundle_sha256 -ne (Get-FileHash -LiteralPath (Join-Path $protoCandidate 'ccl_bundle') -Algorithm SHA256).Hash) { throw "Audit bundle changed: $protoAuditName" }
}
$protoValidation = Get-Content -Raw -LiteralPath (Join-Path $protoCandidateRoot 'validation.txt')
if ($protoValidation -notmatch 'TOTAL 1337 checks; 0 failures') { throw 'Candidate validation did not pass.' }
$protoNativeLights = Get-Content -Raw -LiteralPath (Join-Path $protoCandidateRoot 'native-lights-checks.txt')
if ($protoNativeLights -notmatch 'Checks: 654; exit code: 0' -or $protoNativeLights -match '(?m)^FAIL ') { throw 'Native lamp/buzzer checks did not pass.' }
$protoNativeAux = Get-Content -Raw -LiteralPath (Join-Path $protoCandidateRoot 'native-auxiliary-checks.txt')
if ($protoNativeAux -notmatch 'exit code: 0' -or $protoNativeAux -match '(?m)^FAIL ') { throw 'Native auxiliary checks did not pass.' }
$protoNativeModel = Get-Content -Raw -LiteralPath (Join-Path $protoCandidateRoot 'native-model-polish-checks.txt')
if ($protoNativeModel -notmatch 'Final model polish checks: 119; exit code: 0' -or $protoNativeModel -match '(?m)^FAIL ') { throw 'Native model polish checks did not pass.' }
$protoOldInfo = Get-Content -Raw -LiteralPath (Join-Path $protoDestination 'Info.json') | ConvertFrom-Json
if ($protoOldInfo.Version -ne '0.1.20') { throw 'Installed version changed from the expected 0.1.20 baseline; inspect before installing.' }
$protoStamp = [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')
$protoBackup = [IO.Path]::GetFullPath((Join-Path $protoBuildRoot ('install_backups\0.1.20-before-0.1.21-' + $protoStamp)))
if (-not $protoBackup.StartsWith($protoBuildRoot + '\install_backups\', [StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $protoBackup)) { throw 'Unexpected or existing backup target.' }
New-Item -ItemType Directory -Path $protoBackup | Out-Null
$protoHashes = @()
foreach ($protoName in $protoFiles) {
    $protoOldFile = Join-Path $protoDestination $protoName
    Copy-Item -LiteralPath $protoOldFile -Destination (Join-Path $protoBackup $protoName)
    $protoOldHash = (Get-FileHash -LiteralPath $protoOldFile -Algorithm SHA256).Hash
    if ((Get-FileHash -LiteralPath (Join-Path $protoBackup $protoName) -Algorithm SHA256).Hash -ne $protoOldHash) { throw 'Backup verification failed.' }
    $protoHashes += [pscustomobject]@{name=$protoName; previous_sha256=$protoOldHash; candidate_sha256=(Get-FileHash -LiteralPath (Join-Path $protoCandidate $protoName) -Algorithm SHA256).Hash}
}
if (Get-CimInstance Win32_Process -Filter "Name='DerailValley.exe'") { throw 'Game started during preparation; backup is preserved but installation cancelled.' }
try {
    foreach ($protoRow in $protoHashes) {
        Copy-Item -LiteralPath (Join-Path $protoCandidate $protoRow.name) -Destination (Join-Path $protoDestination $protoRow.name)
        $protoInstalledHash = (Get-FileHash -LiteralPath (Join-Path $protoDestination $protoRow.name) -Algorithm SHA256).Hash
        if ($protoInstalledHash -ne $protoRow.candidate_sha256) { throw "Installation hash mismatch: $($protoRow.name)" }
    }
} catch {
    foreach ($protoName in $protoFiles) { Copy-Item -LiteralPath (Join-Path $protoBackup $protoName) -Destination (Join-Path $protoDestination $protoName) }
    throw
}
$protoReceipt = [pscustomobject]@{
    version='0.1.21'; previous_version='0.1.20'; installed_utc=[DateTime]::UtcNow.ToString('o');
    candidate=$protoCandidate; destination=$protoDestination; backup=$protoBackup;
    game_closed_before_install=$true; verified_files=$protoHashes.Count; files=$protoHashes;
    full_game_acceptance='PENDING'; save_files_changed=$false
}
$protoReceipt | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $protoCandidateRoot 'installation_receipt.json') -Encoding utf8
Write-Output "Installed 0.1.21; all $($protoHashes.Count) files SHA-256 verified. Backup: $protoBackup. No save files changed."

