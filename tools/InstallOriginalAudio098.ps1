param()
$ErrorActionPreference = 'Stop'
$taskRoot = [IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$taskOutput = [IO.Path]::GetFullPath((Join-Path $taskRoot 'build_out\test098_original_audio'))
$taskSource = [IO.Path]::GetFullPath((Join-Path $taskOutput 'Wardale 5AT'))
$taskGame = 'B:\SteamLibrary\steamapps\common\Derail Valley'
$taskMods = Join-Path $taskGame 'Mods'
$taskTarget = [IO.Path]::GetFullPath((Join-Path $taskMods 'PROTO 5AT'))
$taskStage = [IO.Path]::GetFullPath((Join-Path $taskGame ('5AT-audio098-staging-' + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-fff'))))
$taskExpectedPrevious = 'ca30629f06974a6b121537189f7df8f7f3af3e4938910780b21adc58efb81f1c'

function TaskHash([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function TaskAssert([bool]$Okay, [string]$Message) { if (-not $Okay) { throw $Message } }
function TaskGameClosed {
    TaskAssert ((@(Get-Process -Name DerailValley -ErrorAction SilentlyContinue)).Count -eq 0) 'Close Derail Valley before installation.'
}
function TaskInventory([string]$Root) {
    @(Get-ChildItem -LiteralPath $Root -Recurse -File | Sort-Object FullName | ForEach-Object {
        [ordered]@{ path = $_.FullName.Substring($Root.Length + 1); bytes = $_.Length; sha256 = TaskHash $_.FullName }
    })
}
function TaskOtherMods {
    @(Get-ChildItem -LiteralPath $taskMods -Directory | Where-Object FullName -ne $taskTarget | ForEach-Object {
        $taskInfoPath = Join-Path $_.FullName 'Info.json'
        if (Test-Path -LiteralPath $taskInfoPath -PathType Leaf) {
            [ordered]@{ folder = $_.Name; info_sha256 = TaskHash $taskInfoPath }
        }
    } | Sort-Object { $_.folder })
}
function TaskCheckFiles([string]$Root, $Files) {
    TaskAssert ((@(Get-ChildItem -LiteralPath $Root -Recurse -File)).Count -eq $Files.Count) ('Unexpected file count in ' + $Root)
    foreach ($taskFile in $Files) {
        $taskPath = Join-Path $Root $taskFile.path
        TaskAssert ((Test-Path -LiteralPath $taskPath -PathType Leaf) -and
            (Get-Item -LiteralPath $taskPath).Length -eq $taskFile.bytes -and
            (TaskHash $taskPath) -eq $taskFile.sha256) ('File mismatch: ' + $taskPath)
    }
}

TaskGameClosed
TaskAssert ($taskSource -eq (Join-Path $taskRoot 'build_out\test098_original_audio\Wardale 5AT')) 'Unexpected payload path.'
TaskAssert ((Test-Path -LiteralPath $taskSource -PathType Container) -and
    (Resolve-Path -LiteralPath $taskSource).ProviderPath -eq $taskSource) 'Payload path did not resolve to the intended folder.'
TaskAssert ($taskTarget -eq 'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT') 'Unexpected installation target.'
TaskAssert ((Test-Path -LiteralPath $taskTarget -PathType Container) -and
    (Resolve-Path -LiteralPath $taskTarget).ProviderPath -eq $taskTarget) 'Installed target did not resolve to the intended folder.'
TaskAssert ((((Get-Item -LiteralPath $taskSource).Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)) 'Payload must not be a junction.'
TaskAssert ((((Get-Item -LiteralPath $taskTarget).Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)) 'Installation target must not be a junction.'
TaskAssert ($taskStage.StartsWith($taskGame + '\5AT-audio098-staging-', [StringComparison]::OrdinalIgnoreCase)) 'Unexpected staging path.'
TaskAssert (-not (Test-Path -LiteralPath $taskStage)) 'Staging path already exists.'

$taskAuditPath = Join-Path $taskOutput 'preservation-audit.json'
$taskAudit = Get-Content -LiteralPath $taskAuditPath -Raw | ConvertFrom-Json
$taskExpectedBundle = ([string]$taskAudit.candidate_sha256).ToLowerInvariant()
TaskAssert ($taskExpectedBundle -match '^[0-9a-f]{64}$') 'Preservation audit is missing the candidate bundle hash.'
TaskAssert ($taskAudit.checks -gt 0 -and $taskAudit.failures -eq 0 -and
    $taskAudit.baseline_sha256 -eq $taskExpectedPrevious) 'Missing passing audio preservation audit against the installed baseline.'
TaskAssert ((TaskHash (Join-Path $taskSource 'ccl_bundle')) -eq $taskExpectedBundle) 'Candidate bundle differs from preservation audit.'
$taskRuntimePath = Join-Path $taskRoot 'runtime\build098\Wardale5ATPaints.dll'
$taskExpectedRuntime = TaskHash $taskRuntimePath
TaskAssert ((TaskHash (Join-Path $taskSource 'Wardale5ATPaints.dll')) -eq $taskExpectedRuntime) 'Compiled runtime and exported runtime differ.'
$taskInfo = Get-Content -LiteralPath (Join-Path $taskSource 'Info.json') -Raw | ConvertFrom-Json
TaskAssert ($taskInfo.Id -eq 'PROTO5AT' -and $taskInfo.Version -eq '0.9.8' -and
    $taskInfo.EntryMethod -eq 'Wardale5AT.Paints.Load' -and $taskInfo.AssemblyName -eq 'Wardale5ATPaints.dll') 'Wrong candidate identity or entry point.'
TaskAssert (($taskInfo.Requirements -join ',') -eq 'DVCustomCarLoader,DVCustomLicenses') 'Unexpected dependency change.'
$taskValidationPath = Join-Path $taskOutput 'validation.txt'
TaskAssert ((Get-Content -LiteralPath $taskValidationPath -Raw) -match 'TOTAL 1891 checks; 0 failures') 'Missing passing authoring validation.'
$taskNativePath = Join-Path $taskOutput 'original-audio098-checks.txt'
$taskNativeText = Get-Content -LiteralPath $taskNativePath -Raw
$taskNativeMatches = [regex]::Matches($taskNativeText, '(?m)^Checks:\s*(\d+);\s*failures:\s*(\d+)\s*\.?\s*$')
TaskAssert ($taskNativeMatches.Count -eq 1) 'Expected exactly one native audio validation summary.'
$taskNativeCount = [int]$taskNativeMatches[0].Groups[1].Value
TaskAssert ($taskNativeCount -gt 0 -and [int]$taskNativeMatches[0].Groups[2].Value -eq 0) 'Native audio validation has failures or no checks.'
$taskBuildPath = Join-Path $taskOutput 'build_report.txt'
TaskAssert ((Get-Content -LiteralPath $taskBuildPath -Raw) -match '(?m)^warnings: 0\s*$') 'Build report is not passing.'
TaskAssert ((@(Get-ChildItem -LiteralPath $taskSource -Recurse -File -Filter '*.zip')).Count -eq 0) 'Nested ZIP in test payload.'
TaskAssert ((@(Get-ChildItem -LiteralPath (Join-Path $taskSource 'BuiltinPaints') -Recurse -File -Filter 'skin.json')).Count -eq 6) 'Expected six embedded paint definitions.'
TaskAssert ((@(Get-ChildItem -LiteralPath (Join-Path $taskSource 'BuiltinPaints') -Recurse -File -Filter '*.png')).Count -eq 18) 'Expected eighteen embedded 2K paint maps.'
foreach ($taskRequired in @('README.txt','CHANGELOG.txt','BURNER_098.md','AUDIO_098.md',
    'FEATURES.md','HYBRID_ELECTRICS.md','POWER_AND_PHYSICS.md','UNLICENSE','PERMISSIONS.txt','License\license.json')) {
    TaskAssert (Test-Path -LiteralPath (Join-Path $taskSource $taskRequired) -PathType Leaf) ('Missing payload file: ' + $taskRequired)
}
TaskAssert ((TaskHash (Join-Path $taskTarget 'ccl_bundle')) -eq $taskExpectedPrevious) 'Installed bundle changed; stop before replacement.'
$taskPreviousInfo = Get-Content -LiteralPath (Join-Path $taskTarget 'Info.json') -Raw | ConvertFrom-Json
TaskAssert ($taskPreviousInfo.Id -eq 'PROTO5AT' -and $taskPreviousInfo.Version -eq '0.9.8') 'Unexpected installed mod identity/version.'
$taskFiles = TaskInventory $taskSource
$taskOtherBefore = TaskOtherMods
$taskSettings = Join-Path $taskGame 'UnityModManager\Params.xml'
$taskSettingsBefore = if (Test-Path -LiteralPath $taskSettings -PathType Leaf) { TaskHash $taskSettings } else { $null }
$taskEvidence = [ordered]@{
    authoring = @{ checks = 1891; failures = 0; sha256 = TaskHash $taskValidationPath }
    native_audio = @{ checks = $taskNativeCount; failures = 0; sha256 = TaskHash $taskNativePath }
    preservation = @{ checks = [int]$taskAudit.checks; failures = 0; sha256 = TaskHash $taskAuditPath; candidate_sha256 = $taskExpectedBundle }
    build_report_sha256 = TaskHash $taskBuildPath
}

TaskGameClosed
New-Item -ItemType Directory -Path $taskStage | Out-Null
foreach ($taskFile in $taskFiles) {
    $taskDestination = Join-Path $taskStage $taskFile.path
    $taskParent = Split-Path $taskDestination -Parent
    if (-not (Test-Path -LiteralPath $taskParent)) { New-Item -ItemType Directory -Path $taskParent -Force | Out-Null }
    Copy-Item -LiteralPath (Join-Path $taskSource $taskFile.path) -Destination $taskDestination
}
TaskCheckFiles $taskStage $taskFiles
TaskGameClosed
# Resolve/check both exact mutation targets immediately before recursive delete
# and move. James explicitly authorised installation without a rollback copy.
TaskAssert ($taskTarget -eq 'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT' -and
    (Resolve-Path -LiteralPath $taskTarget).ProviderPath -eq $taskTarget -and
    (((Get-Item -LiteralPath $taskTarget).Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)) 'Refuse unexpected recursive-delete target.'
TaskAssert ($taskStage.StartsWith($taskGame + '\5AT-audio098-staging-', [StringComparison]::OrdinalIgnoreCase) -and
    (Resolve-Path -LiteralPath $taskStage).ProviderPath -eq $taskStage -and
    (((Get-Item -LiteralPath $taskStage).Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)) 'Refuse unexpected move source.'
TaskAssert ((TaskHash (Join-Path $taskTarget 'ccl_bundle')) -eq $taskExpectedPrevious) 'Installed bundle changed during staging.'
Remove-Item -LiteralPath $taskTarget -Recurse -Force
Move-Item -LiteralPath $taskStage -Destination $taskTarget
TaskCheckFiles $taskTarget $taskFiles
$taskOtherAfter = TaskOtherMods
TaskAssert (($taskOtherBefore | ConvertTo-Json -Depth 5 -Compress) -eq
    ($taskOtherAfter | ConvertTo-Json -Depth 5 -Compress)) 'Other mod Info.json identities changed during installation.'
$taskSettingsAfter = if (Test-Path -LiteralPath $taskSettings -PathType Leaf) { TaskHash $taskSettings } else { $null }
TaskAssert ($taskSettingsBefore -eq $taskSettingsAfter) 'UMM settings changed during installation.'

$taskReceipt = [ordered]@{
    installed_at_utc = [DateTime]::UtcNow.ToString('o'); source = $taskSource; target = $taskTarget
    version = '0.9.8'; replaced_version = '0.9.8'; previous_bundle_sha256 = $taskExpectedPrevious
    bundle_sha256 = $taskExpectedBundle; runtime_sha256 = $taskExpectedRuntime
    verified_files = $taskFiles.Count; validation = $taskEvidence
    rollback_created = $false; final_zip_created = $false; game_launched = $false
    other_mod_info_files_checked = $taskOtherBefore.Count; other_mod_info_files_unchanged = $true
    checked_other_mod_info_inventory = $taskOtherBefore
    umm_settings_path = $taskSettings; umm_settings_sha256 = $taskSettingsAfter; umm_settings_unchanged = $true
    comparison_scope = 'All installed candidate files; other mods Info.json files and UMM Params.xml only. Other unrelated mod payload files were not compared.'
    existing_runtime_cache_removed_with_old_install = $true; files = $taskFiles
}
$taskReceipt | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $taskOutput 'installation-receipt.json') -Encoding utf8
Write-Output ('Installed local 0.9.8 original audio; verified ' + $taskFiles.Count + ' exact files; no rollback, ZIP or game launch.')
