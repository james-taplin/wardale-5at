param()
$ErrorActionPreference = 'Stop'
$taskRoot = [IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$taskOutput = Join-Path $taskRoot 'build_out\test098_burner'
$taskSource = Join-Path $taskOutput 'Wardale 5AT'
$taskGame = 'B:\SteamLibrary\steamapps\common\Derail Valley'
$taskMods = Join-Path $taskGame 'Mods'
$taskTarget = [IO.Path]::GetFullPath((Join-Path $taskMods 'PROTO 5AT'))
$taskStage = [IO.Path]::GetFullPath((Join-Path $taskGame ('5AT-install098-staging-' + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss'))))
$taskExpectedBundle = 'ca30629f06974a6b121537189f7df8f7f3af3e4938910780b21adc58efb81f1c'
$taskExpectedRuntime = '66fa71428a414c2c9dffd2f6d80d58136c0c62db60cccff08791b4f5cb31822f'
$taskExpectedPrevious = 'aa73f3a8993c6d6a3c1bbd8a3874ad2dd972ed9729774c39b962a675b1e48960'

function TaskHash([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function TaskAssert([bool]$Okay, [string]$Message) { if (-not $Okay) { throw $Message } }
function TaskInventory([string]$Root) {
    @(Get-ChildItem -LiteralPath $Root -Recurse -File | Sort-Object FullName | ForEach-Object {
        [ordered]@{ path = $_.FullName.Substring($Root.Length + 1); bytes = $_.Length; sha256 = TaskHash $_.FullName }
    })
}
function TaskOtherMods {
    @(Get-ChildItem -LiteralPath $taskMods -Directory | Where-Object FullName -ne $taskTarget | ForEach-Object {
        $taskInfo = Join-Path $_.FullName 'Info.json'
        if (Test-Path -LiteralPath $taskInfo -PathType Leaf) {
            [ordered]@{ folder = $_.Name; info_sha256 = TaskHash $taskInfo }
        }
    } | Sort-Object { $_.folder })
}
function TaskCheckFiles([string]$Root, $Files) {
    TaskAssert ((@(Get-ChildItem -LiteralPath $Root -Recurse -File)).Count -eq $Files.Count) ('Unexpected file count in ' + $Root)
    foreach ($taskFile in $Files) {
        $taskPath = Join-Path $Root $taskFile.path
        TaskAssert ((Test-Path -LiteralPath $taskPath -PathType Leaf) -and (TaskHash $taskPath) -eq $taskFile.sha256) ('File mismatch: ' + $taskPath)
    }
}

TaskAssert ((@(Get-Process -Name DerailValley -ErrorAction SilentlyContinue)).Count -eq 0) 'Close Derail Valley before installation.'
TaskAssert ($taskTarget -eq 'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT') 'Unexpected installation target.'
TaskAssert ($taskStage.StartsWith($taskGame + '\5AT-install098-staging-', [StringComparison]::OrdinalIgnoreCase)) 'Unexpected staging path.'
TaskAssert (-not (Test-Path -LiteralPath $taskStage)) 'Staging path already exists.'
TaskAssert ((TaskHash (Join-Path $taskSource 'ccl_bundle')) -eq $taskExpectedBundle) 'Candidate bundle differs from final audited bundle.'
TaskAssert ((TaskHash (Join-Path $taskSource 'Wardale5ATPaints.dll')) -eq $taskExpectedRuntime) 'Candidate runtime differs from final tested runtime.'
TaskAssert ((TaskHash (Join-Path $taskRoot 'runtime\build098\Wardale5ATPaints.dll')) -eq $taskExpectedRuntime) 'Compiled runtime and exported runtime differ.'
$taskInfo = Get-Content -LiteralPath (Join-Path $taskSource 'Info.json') -Raw | ConvertFrom-Json
TaskAssert ($taskInfo.Id -eq 'PROTO5AT' -and $taskInfo.Version -eq '0.9.8' -and $taskInfo.EntryMethod -eq 'Wardale5AT.Paints.Load') 'Wrong candidate identity or entry point.'
TaskAssert (($taskInfo.Requirements -join ',') -eq 'DVCustomCarLoader,DVCustomLicenses') 'Unexpected dependency change.'
$taskAudit = Get-Content -LiteralPath (Join-Path $taskOutput 'preservation-audit.json') -Raw | ConvertFrom-Json
TaskAssert ($taskAudit.checks -eq 645 -and $taskAudit.failures -eq 0 -and $taskAudit.candidate_sha256 -eq $taskExpectedBundle) 'Preservation audit is not bound to this bundle.'
TaskAssert ((Get-Content -LiteralPath (Join-Path $taskOutput 'validation.txt') -Raw) -match 'TOTAL 1891 checks; 0 failures') 'Missing passing authoring validation.'
TaskAssert ((Get-Content -LiteralPath (Join-Path $taskOutput 'burner098-checks.txt') -Raw) -match 'Checks: 100; failures: 0\.') 'Missing passing native/asset validation.'
TaskAssert ((Get-Content -LiteralPath (Join-Path $taskOutput 'logic-tests\handover-checks.txt') -Raw) -match 'Checks: 17; failures: 0\.') 'Missing passing compiled-logic validation.'
TaskAssert ((Get-Content -LiteralPath (Join-Path $taskOutput 'build_report.txt') -Raw) -match 'warnings: 0') 'Build report is not passing.'
TaskAssert ((@(Get-ChildItem -LiteralPath $taskSource -Recurse -File -Filter '*.zip')).Count -eq 0) 'Nested ZIP in test payload.'
TaskAssert ((@(Get-ChildItem -LiteralPath (Join-Path $taskSource 'BuiltinPaints') -Recurse -File -Filter 'skin.json')).Count -eq 6) 'Expected six embedded paint definitions.'
TaskAssert ((@(Get-ChildItem -LiteralPath (Join-Path $taskSource 'BuiltinPaints') -Recurse -File -Filter '*.png')).Count -eq 18) 'Expected eighteen embedded 2K paint maps.'
foreach ($taskRequired in @('README.txt','CHANGELOG.txt','BURNER_098.md','FEATURES.md','HYBRID_ELECTRICS.md','POWER_AND_PHYSICS.md','UNLICENSE','PERMISSIONS.txt','License\license.json')) {
    TaskAssert (Test-Path -LiteralPath (Join-Path $taskSource $taskRequired) -PathType Leaf) ('Missing payload file: ' + $taskRequired)
}
TaskAssert ((TaskHash (Join-Path $taskTarget 'ccl_bundle')) -eq $taskExpectedPrevious) 'Installed bundle changed since pre-install inspection; stop before replacement.'
TaskAssert ((((Get-Item -LiteralPath $taskTarget).Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)) 'Installation target must not be a junction.'
$taskFiles = TaskInventory $taskSource
$taskOtherBefore = TaskOtherMods
$taskSettings = Join-Path $taskGame 'UnityModManager\Params.xml'
$taskSettingsBefore = if (Test-Path -LiteralPath $taskSettings) { TaskHash $taskSettings } else { $null }

New-Item -ItemType Directory -Path $taskStage | Out-Null
foreach ($taskFile in $taskFiles) {
    $taskDestination = Join-Path $taskStage $taskFile.path
    $taskParent = Split-Path $taskDestination -Parent
    if (-not (Test-Path -LiteralPath $taskParent)) { New-Item -ItemType Directory -Path $taskParent -Force | Out-Null }
    Copy-Item -LiteralPath (Join-Path $taskSource $taskFile.path) -Destination $taskDestination
}
TaskCheckFiles $taskStage $taskFiles
TaskAssert ((@(Get-Process -Name DerailValley -ErrorAction SilentlyContinue)).Count -eq 0) 'Game opened while staging; replacement cancelled.'
# Both resolved absolute mutation targets were checked above. User explicitly
# requested replacement without retaining an installed rollback copy.
TaskAssert ($taskTarget -eq 'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT') 'Refuse an unexpected recursive-delete path.'
TaskAssert ($taskStage.StartsWith($taskGame + '\5AT-install098-staging-', [StringComparison]::OrdinalIgnoreCase)) 'Refuse an unexpected move source.'
Remove-Item -LiteralPath $taskTarget -Recurse -Force
Move-Item -LiteralPath $taskStage -Destination $taskTarget
TaskCheckFiles $taskTarget $taskFiles
$taskOtherAfter = TaskOtherMods
TaskAssert (($taskOtherBefore | ConvertTo-Json -Depth 5 -Compress) -eq ($taskOtherAfter | ConvertTo-Json -Depth 5 -Compress)) 'Other mod identities changed during installation.'
$taskSettingsAfter = if (Test-Path -LiteralPath $taskSettings) { TaskHash $taskSettings } else { $null }
TaskAssert ($taskSettingsBefore -eq $taskSettingsAfter) 'UMM settings changed during installation.'

$taskValidation = [ordered]@{
    version = '0.9.8'; status = 'UNPACKAGED DEVELOPMENT CANDIDATE; live-game acceptance pending'
    bundle_sha256 = $taskExpectedBundle; runtime_sha256 = $taskExpectedRuntime
    authoring = @{ checks = 1891; failures = 0 }; native_and_assets = @{ checks = 100; failures = 0 }
    compiled_logic = @{ checks = 17; failures = 0 }; preservation = @{ checks = 645; failures = 0 }
    standard_startup_seconds = 302.5; hot_native_test_minutes = 30
    visual_review = 'Two temporary-scene cab previews inspected; gameplay camera/lighting not certified'
    final_zip_created = $false; realistic_firing_adapter_built = $false
    files = $taskFiles
}
$taskValidation | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $taskOutput 'unpackaged-validation.json') -Encoding utf8
$taskReceipt = [ordered]@{
    installed_at_utc = [DateTime]::UtcNow.ToString('o'); source = $taskSource; target = $taskTarget
    version = '0.9.8'; replaced_version = '0.9.7'; previous_bundle_sha256 = $taskExpectedPrevious
    bundle_sha256 = $taskExpectedBundle; runtime_sha256 = $taskExpectedRuntime; verified_files = $taskFiles.Count
    rollback_created = $false; final_zip_created = $false; game_launched = $false
    other_mod_info_files_unchanged = $taskOtherBefore.Count; umm_settings_unchanged = $true
    existing_runtime_cache_removed_with_old_install = $true; files = $taskFiles
}
$taskReceipt | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $taskOutput 'installation-receipt.json') -Encoding utf8
Write-Output ('Installed local 0.9.8; verified ' + $taskFiles.Count + ' exact files; no rollback copy, ZIP or game launch.')
