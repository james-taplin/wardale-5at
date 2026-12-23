# Installs the current 0.9.6 access release and its separate 2K paint companion.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$installProject = Split-Path $PSScriptRoot -Parent
$installOutput = Join-Path $installProject 'build_out\release096_access_safety'
$installMods = 'B:\SteamLibrary\steamapps\common\Derail Valley\Mods'
$installParamsPath = 'B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed\UnityModManager\Params.xml'
$installMainTarget = [IO.Path]::GetFullPath((Join-Path $installMods 'PROTO 5AT'))
$installPaintTarget = [IO.Path]::GetFullPath((Join-Path $installMods 'Wardale 5AT Builtin Paints'))
if ($installMainTarget -ne 'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT' -or
    $installPaintTarget -ne 'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\Wardale 5AT Builtin Paints') { throw 'Unexpected target paths.' }
if (Get-CimInstance Win32_Process -Filter "Name='DerailValley.exe'") { throw 'Close Derail Valley before installation.' }
$installRecord = Get-Content -Raw -LiteralPath (Join-Path $installOutput 'release-validation.json') | ConvertFrom-Json
$installPackages = @(
    [pscustomobject]@{id='PROTO5AT'; archive=$installRecord.archive.path; hash=$installRecord.archive.sha256; root='Wardale 5AT'; target=$installMainTarget},
    [pscustomobject]@{id='PROTO5AT_BuiltinPaints'; archive=$installRecord.unchanged_companion.path; hash=$installRecord.unchanged_companion.sha256; root='Wardale 5AT Builtin Paints'; target=$installPaintTarget}
)
$installOldInfo = Get-Content -Raw -LiteralPath (Join-Path $installMainTarget 'Info.json') | ConvertFrom-Json
if ($installOldInfo.Id -ne 'PROTO5AT' -or $installOldInfo.Version -notin @('0.9.5','0.9.6')) { throw 'Unexpected installed main version.' }

# Snapshot the separate 4K/livery packs and Skin Manager; these are not targets.
$installProtected = @('5AT_SOL_Liveries_4K','5AT_Wardale_Liveries','SkinManagerMod','Wardale_Brakes')
$installProtectedHashes = @{}
foreach ($installName in $installProtected) {
    $installPath = Join-Path $installMods $installName
    if (Test-Path -LiteralPath $installPath) {
        foreach ($installFile in Get-ChildItem -LiteralPath $installPath -Recurse -File) {
            $installProtectedHashes[$installFile.FullName] = (Get-FileHash -LiteralPath $installFile.FullName -Algorithm SHA256).Hash
        }
    }
}
$installParamsBefore = [IO.File]::ReadAllText($installParamsPath)
[xml]$installParams = $installParamsBefore
foreach ($installId in @('PROTO5AT','SkinManagerMod','DVCustomCarLoader','DVCustomLicenses')) {
    $installNode = $installParams.SelectSingleNode("/Param/ModParams/Mod[@Id='$installId']")
    if ($null -eq $installNode -or $installNode.GetAttribute('Enabled') -ne 'true') { throw "Required enabled mod missing: $installId" }
}

$installStage = [IO.Path]::GetFullPath((Join-Path $installOutput ('install-stage-' + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfffZ'))))
if (-not $installStage.StartsWith([IO.Path]::GetFullPath($installOutput) + '\', [StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $installStage)) { throw 'Unexpected staging target.' }
New-Item -ItemType Directory -Path $installStage | Out-Null
$installPayloads = @()
Add-Type -AssemblyName System.IO.Compression.FileSystem
foreach ($installPackage in $installPackages) {
    if ((Get-FileHash -LiteralPath $installPackage.archive -Algorithm SHA256).Hash -ne $installPackage.hash) { throw 'Release ZIP hash mismatch.' }
    $installZip = [IO.Compression.ZipFile]::OpenRead($installPackage.archive)
    try {
        foreach ($installEntry in $installZip.Entries) {
            if (-not $installEntry.FullName.StartsWith($installPackage.root + '/') -or
                $installEntry.FullName -match '(^|/)\.\.(/|$)|:|\\' -or
                $installEntry.FullName -match '\.(zip|dll)$') { throw 'Unexpected archive entry.' }
        }
    } finally { $installZip.Dispose() }
    Expand-Archive -LiteralPath $installPackage.archive -DestinationPath $installStage
    $installSource = Join-Path $installStage $installPackage.root
    $installInfo = Get-Content -Raw -LiteralPath (Join-Path $installSource 'Info.json') | ConvertFrom-Json
    if ($installInfo.Id -ne $installPackage.id -or $installInfo.Version -ne '0.9.6') { throw 'Staged mod identity/version mismatch.' }
    if ($installPackage.id -eq 'PROTO5AT' -and (Test-Path -LiteralPath (Join-Path $installSource 'BuiltinPaints'))) { throw 'Obsolete embedded paints in new main.' }
    $installPayload = @()
    foreach ($installFile in Get-ChildItem -LiteralPath $installSource -Recurse -File) {
        $installRelative = $installFile.FullName.Substring($installSource.Length + 1)
        $installPayload += [pscustomobject]@{path=$installRelative;sha256=(Get-FileHash -LiteralPath $installFile.FullName -Algorithm SHA256).Hash}
    }
    $installPayloads += [pscustomobject]@{package=$installPackage;source=$installSource;files=$installPayload}
}
if (Get-CimInstance Win32_Process -Filter "Name='DerailValley.exe'") { throw 'Game started; installation cancelled before replacement.' }

# Exactly two previously checked absolute mod targets. No other mod or save path.
foreach ($installPayload in $installPayloads) {
    $installTarget = [IO.Path]::GetFullPath($installPayload.package.target)
    if ($installTarget -notin @($installMainTarget,$installPaintTarget) -or
        -not $installTarget.StartsWith($installMods + '\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Invalid replacement target.' }
    if (Test-Path -LiteralPath $installTarget) {
        $installExisting = Get-Item -LiteralPath $installTarget -Force
        if ($installExisting.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Refusing to replace a linked mod directory.' }
        $installLinks = @(Get-ChildItem -LiteralPath $installTarget -Recurse -Force | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint })
        if ($installLinks.Count) { throw 'Refusing to replace a mod directory containing links.' }
        Remove-Item -LiteralPath $installTarget -Recurse -Force
    }
    Copy-Item -LiteralPath $installPayload.source -Destination $installTarget -Recurse
    $installActual = @(Get-ChildItem -LiteralPath $installTarget -Recurse -File)
    if ($installActual.Count -ne $installPayload.files.Count) { throw 'Installed file count mismatch.' }
    foreach ($installFile in $installPayload.files) {
        if ((Get-FileHash -LiteralPath (Join-Path $installTarget $installFile.path) -Algorithm SHA256).Hash -ne $installFile.sha256) { throw 'Installed payload hash mismatch.' }
    }
}

# Explicitly enable the newly installed data mod using the existing UMM schema.
# Preserve all existing XML text and settings; add only the missing mod entry.
$installPaintNode = $installParams.SelectSingleNode("/Param/ModParams/Mod[@Id='PROTO5AT_BuiltinPaints']")
$installParamsChanged = $false
if ($null -eq $installPaintNode) {
    $installAddition = '    <Mod Id="PROTO5AT_BuiltinPaints" Enabled="true">' + "`r`n" +
        '      <Hotkey><keyCode>None</keyCode><modifiers>0</modifiers></Hotkey>' + "`r`n" + '    </Mod>' + "`r`n"
    $installParamsAfter = $installParamsBefore.Replace('  </ModParams>', $installAddition + '  </ModParams>')
    if ($installParamsAfter -eq $installParamsBefore) { throw 'Could not add UMM paint enabled entry.' }
    [xml]$installVerifiedXml = $installParamsAfter
    if ($installVerifiedXml.SelectSingleNode("/Param/ModParams/Mod[@Id='PROTO5AT_BuiltinPaints']").GetAttribute('Enabled') -ne 'true') { throw 'Invalid UMM XML addition.' }
    [IO.File]::WriteAllText($installParamsPath,$installParamsAfter,[Text.UTF8Encoding]::new($false))
    $installParamsChanged = $true
} elseif ($installPaintNode.GetAttribute('Enabled') -ne 'true') {
    throw 'Paint mod is explicitly disabled; installation complete but enabling must be reviewed.'
}
foreach ($installPath in $installProtectedHashes.Keys) {
    if ((Get-FileHash -LiteralPath $installPath -Algorithm SHA256).Hash -ne $installProtectedHashes[$installPath]) { throw 'Protected mod changed during installation.' }
}
if (Test-Path -LiteralPath (Join-Path $installMainTarget 'BuiltinPaints')) { throw 'Old embedded paints remain.' }
$installIds = @()
foreach ($installDir in Get-ChildItem -LiteralPath $installMods -Directory) {
    $installInfoPath = Join-Path $installDir.FullName 'Info.json'
    if (Test-Path -LiteralPath $installInfoPath) {
        $installInfo = Get-Content -Raw -LiteralPath $installInfoPath | ConvertFrom-Json
        if ($installInfo.Id -in @('PROTO5AT','PROTO5AT_BuiltinPaints')) { $installIds += [pscustomobject]@{id=$installInfo.Id;version=$installInfo.Version;path=$installDir.FullName} }
    }
}
if (@($installIds | Where-Object id -eq 'PROTO5AT').Count -ne 1 -or @($installIds | Where-Object id -eq 'PROTO5AT_BuiltinPaints').Count -ne 1) { throw 'Duplicate or missing installed mod identity.' }
$installReceipt = [pscustomobject]@{
    installed_utc=[DateTime]::UtcNow.ToString('o');version='0.9.6';previous_main_version=$installOldInfo.Version;
    game_closed=$true;old_main_replaced_cleanly=$true;obsolete_embedded_paints_removed=$true;
    mods=$installIds;umm_paints_enabled=$true;umm_params_entry_added=$installParamsChanged;
    protected_mod_files_verified=$installProtectedHashes.Count;save_files_changed=$false;
    live_game_acceptance='pending; game not launched';
    payloads=@($installPayloads | ForEach-Object { [pscustomobject]@{id=$_.package.id;archive=$_.package.archive;archive_sha256=$_.package.hash;target=$_.package.target;verified_files=$_.files.Count;files=$_.files} })
}
$installReceipt | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $installOutput 'installation_receipt.json') -Encoding utf8
if (-not $installStage.StartsWith([IO.Path]::GetFullPath($installOutput) + '\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe staging cleanup path.' }
Remove-Item -LiteralPath $installStage -Recurse -Force
Write-Output ('Installed 0.9.6 main + 0.9.6 built-in paints. Verified files: ' + (($installPayloads | ForEach-Object { $_.files.Count }) -join ' + '))
Write-Output ('Unchanged separate skin/brake/Skin Manager files verified: ' + $installProtectedHashes.Count)
Write-Output ('Receipt: ' + (Join-Path $installOutput 'installation_receipt.json'))
