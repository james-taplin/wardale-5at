$ErrorActionPreference = 'Stop'
$releaseRoot098 = [IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$releaseOut098 = Join-Path $releaseRoot098 'build_out\release098'
$releaseRecord098 = Get-Content -LiteralPath (Join-Path $releaseOut098 'release-validation.json') -Raw | ConvertFrom-Json
$releaseGame098 = 'B:\SteamLibrary\steamapps\common\Derail Valley'
$releaseMods098 = Join-Path $releaseGame098 'Mods'
$releaseTarget098 = [IO.Path]::GetFullPath((Join-Path $releaseMods098 'PROTO 5AT'))
$releaseStage098 = Join-Path $releaseGame098 ('5AT-release098-stage-' + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-fff'))
$releasePrevious098 = '5f5677f9688996c63a1d2e0f3fecab9d8e70999f43f67a44d95adbbbc6b67742'
function ReleaseHash098([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function ReleaseAssert098([bool]$Okay,[string]$Message) { if (-not $Okay) { throw $Message } }
function ReleaseClosed098 { ReleaseAssert098 ((@(Get-Process -Name DerailValley -ErrorAction SilentlyContinue)).Count -eq 0) 'Derail Valley must be closed.' }
function ReleaseCheck098([string]$Root) {
    ReleaseAssert098 ((@(Get-ChildItem -LiteralPath $Root -Recurse -File)).Count -eq $releaseRecord098.files.Count) ('Unexpected file count: ' + $Root)
    foreach ($releaseFile098 in $releaseRecord098.files) {
        $releasePath098 = Join-Path $Root $releaseFile098.path
        ReleaseAssert098 ((Test-Path -LiteralPath $releasePath098 -PathType Leaf) -and
            (Get-Item -LiteralPath $releasePath098).Length -eq $releaseFile098.bytes -and
            (ReleaseHash098 $releasePath098) -eq $releaseFile098.sha256) ('Release file mismatch: ' + $releasePath098)
    }
}
function ReleaseOthers098 {
    @(Get-ChildItem -LiteralPath $releaseMods098 -Directory | Where-Object FullName -ne $releaseTarget098 | ForEach-Object {
        $releaseOtherInfo098 = Join-Path $_.FullName 'Info.json'
        if (Test-Path -LiteralPath $releaseOtherInfo098 -PathType Leaf) { [ordered]@{ folder=$_.Name; hash=ReleaseHash098 $releaseOtherInfo098 } }
    } | Sort-Object { $_.folder })
}
ReleaseClosed098
ReleaseAssert098 ($releaseRecord098.version -eq '0.9.8' -and $releaseRecord098.archive_ready) 'Release is not validated for packaging.'
ReleaseAssert098 ($releaseRecord098.authoring_failures -eq 0 -and $releaseRecord098.native_motion_failures -eq 0 -and $releaseRecord098.native_damage_failures -eq 0 -and $releaseRecord098.finish_preservation_failures -eq 0) 'Release checks failed.'
$releaseArchive098 = Join-Path $releaseOut098 'Wardale 5AT 0.9.8.zip'
ReleaseAssert098 ((ReleaseHash098 $releaseArchive098) -eq $releaseRecord098.archive.sha256) 'Archive changed since verification.'
ReleaseAssert098 ($releaseTarget098 -eq 'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT' -and (Resolve-Path -LiteralPath $releaseTarget098).ProviderPath -eq $releaseTarget098) 'Unexpected installed target.'
ReleaseAssert098 ((((Get-Item -LiteralPath $releaseTarget098).Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)) 'Installed mod is a junction.'
ReleaseAssert098 ((@(Get-ChildItem -LiteralPath $releaseTarget098 -Recurse -Attributes ReparsePoint)).Count -eq 0) 'Installed mod contains junctions.'
ReleaseAssert098 ((ReleaseHash098 (Join-Path $releaseTarget098 'ccl_bundle')) -eq $releasePrevious098) 'Installed bundle changed before replacement.'
$releaseOldInfo098 = Get-Content -LiteralPath (Join-Path $releaseTarget098 'Info.json') -Raw | ConvertFrom-Json
ReleaseAssert098 ($releaseOldInfo098.Id -eq 'PROTO5AT') 'Unexpected installed identity.'
ReleaseAssert098 (-not (Test-Path -LiteralPath $releaseStage098)) 'Staging path already exists.'
$releaseOtherBefore098 = ReleaseOthers098
$releaseSettings098 = Join-Path $releaseGame098 'UnityModManager\Params.xml'
$releaseSettingsBefore098 = if (Test-Path -LiteralPath $releaseSettings098) { ReleaseHash098 $releaseSettings098 } else { $null }
Expand-Archive -LiteralPath $releaseArchive098 -DestinationPath $releaseStage098
$releasePayload098 = [IO.Path]::GetFullPath((Join-Path $releaseStage098 'Wardale 5AT'))
ReleaseCheck098 $releasePayload098
ReleaseClosed098
# Exact resolved paths are checked immediately before recursive replacement.
# James requested installation and previously specified no rollback copy.
ReleaseAssert098 ($releaseTarget098 -eq 'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT' -and (Resolve-Path -LiteralPath $releaseTarget098).ProviderPath -eq $releaseTarget098 -and (((Get-Item -LiteralPath $releaseTarget098).Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)) 'Unsafe delete target.'
ReleaseAssert098 ($releasePayload098.StartsWith($releaseGame098 + '\5AT-release098-stage-', [StringComparison]::OrdinalIgnoreCase) -and (Resolve-Path -LiteralPath $releasePayload098).ProviderPath -eq $releasePayload098 -and (((Get-Item -LiteralPath $releasePayload098).Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)) 'Unsafe move source.'
ReleaseAssert098 ((ReleaseHash098 (Join-Path $releaseTarget098 'ccl_bundle')) -eq $releasePrevious098) 'Installed bundle changed during staging.'
Remove-Item -LiteralPath $releaseTarget098 -Recurse -Force
Move-Item -LiteralPath $releasePayload098 -Destination $releaseTarget098
Remove-Item -LiteralPath $releaseStage098
ReleaseCheck098 $releaseTarget098
$releaseOtherAfter098 = ReleaseOthers098
ReleaseAssert098 (($releaseOtherBefore098 | ConvertTo-Json -Depth 5 -Compress) -eq ($releaseOtherAfter098 | ConvertTo-Json -Depth 5 -Compress)) 'Other mod manifests changed.'
$releaseSettingsAfter098 = if (Test-Path -LiteralPath $releaseSettings098) { ReleaseHash098 $releaseSettings098 } else { $null }
ReleaseAssert098 ($releaseSettingsBefore098 -eq $releaseSettingsAfter098) 'UMM settings changed.'
[ordered]@{
    installed_at_utc=[DateTime]::UtcNow.ToString('o'); version='0.9.8'; target=$releaseTarget098
    source_archive=$releaseArchive098; archive_sha256=$releaseRecord098.archive.sha256
    bundle_sha256=ReleaseHash098 (Join-Path $releaseTarget098 'ccl_bundle')
    runtime_sha256=ReleaseHash098 (Join-Path $releaseTarget098 'Wardale5ATPaints.dll')
    previous_bundle_sha256=$releasePrevious098; verified_files=$releaseRecord098.files.Count
    rollback_created=$false; final_zip_created=$true; game_launched=$false
    other_mod_manifests_unchanged=$true; umm_settings_unchanged=$true
    other_mod_manifests_checked=$releaseOtherBefore098.Count; umm_settings_sha256=$releaseSettingsAfter098
    comparison_scope='All installed archive files plus other mod Info.json files and UMM Params.xml only'
    game_acceptance_pending=$true; files=$releaseRecord098.files
} | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $releaseOut098 'installation-receipt.json') -Encoding utf8
Write-Output ('Installed the verified 0.9.8 ZIP payload and checked ' + $releaseRecord098.files.Count + ' files exactly')
