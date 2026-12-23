# Install only the validated material candidate, after the game has closed.
$ErrorActionPreference = 'Stop'
$materialRoot = Split-Path $PSScriptRoot -Parent
$materialRelease = Join-Path $materialRoot 'build_out\test26_ancillary_indicators'
$materialManifestPath = Join-Path $materialRelease 'release_manifest.json'
$materialManifest = Get-Content -LiteralPath $materialManifestPath -Raw | ConvertFrom-Json
$materialGame = 'B:\SteamLibrary\steamapps\common\Derail Valley'
if (Get-CimInstance Win32_Process -Filter "Name='DerailValley.exe'") { throw 'Close Derail Valley before installing this staged gameplay and material update.' }
if ($materialManifest.model_version -ne '0.1.25' -or $materialManifest.skin_version -ne '1.0.1') { throw 'Unexpected release manifest.' }
$materialOldModel = Get-Content -LiteralPath (Join-Path $materialGame 'Mods\PROTO 5AT\Info.json') -Raw | ConvertFrom-Json
$materialOldSkin = Get-Content -LiteralPath (Join-Path $materialGame 'Mods\5AT_Exterior_Liveries_4K\Info.json') -Raw | ConvertFrom-Json
if ($materialOldModel.Version -ne '0.1.24' -or $materialOldSkin.Version -ne '1.0.1') { throw 'Installed baseline changed; inspect before installing.' }
$materialResolved = @()
foreach ($materialFile in $materialManifest.files) {
    $materialSource = [IO.Path]::GetFullPath((Join-Path $materialRoot $materialFile.source))
    $materialTarget = [IO.Path]::GetFullPath((Join-Path (Join-Path $materialGame 'Mods') $materialFile.target))
    if (-not $materialSource.StartsWith($materialRoot + '\build_out\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Source outside build_out.' }
    if (-not ($materialTarget.StartsWith($materialGame + '\Mods\PROTO 5AT\', [StringComparison]::OrdinalIgnoreCase) -or $materialTarget.StartsWith($materialGame + '\Mods\5AT_Exterior_Liveries_4K\', [StringComparison]::OrdinalIgnoreCase))) { throw 'Unexpected install target.' }
    if ((Get-FileHash -LiteralPath $materialSource -Algorithm SHA256).Hash -ne $materialFile.sha256) { throw "Candidate changed: $materialSource" }
    if (-not (Test-Path -LiteralPath $materialTarget -PathType Leaf)) { throw "Unexpected new target: $materialTarget" }
    $materialResolved += [pscustomobject]@{source=$materialSource; target=$materialTarget; relative=$materialFile.target; sha256=$materialFile.sha256}
}
$materialBackup = Join-Path $materialRoot ('build_out\install_backups\gameplay-0.1.24-1.0.1-' + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss'))
if (Test-Path -LiteralPath $materialBackup) { throw 'Backup already exists.' }
foreach ($materialRow in $materialResolved) {
    $materialBackupFile = Join-Path $materialBackup $materialRow.relative
    New-Item -ItemType Directory -Path (Split-Path $materialBackupFile -Parent) -Force | Out-Null
    Copy-Item -LiteralPath $materialRow.target -Destination $materialBackupFile
    if ((Get-FileHash -LiteralPath $materialRow.target).Hash -ne (Get-FileHash -LiteralPath $materialBackupFile).Hash) { throw 'Backup verification failed.' }
}
if (Get-CimInstance Win32_Process -Filter "Name='DerailValley.exe'") { throw 'Game started during preparation; installation cancelled.' }
try {
    foreach ($materialRow in $materialResolved) {
        Copy-Item -LiteralPath $materialRow.source -Destination $materialRow.target
        if ((Get-FileHash -LiteralPath $materialRow.target -Algorithm SHA256).Hash -ne $materialRow.sha256) { throw 'Installed hash mismatch.' }
    }
} catch {
    foreach ($materialRow in $materialResolved) { Copy-Item -LiteralPath (Join-Path $materialBackup $materialRow.relative) -Destination $materialRow.target }
    throw
}
[pscustomobject]@{model_version='0.1.25';skin_version='1.0.1';backup=$materialBackup;installed_utc=[DateTime]::UtcNow.ToString('o');verified_files=$materialResolved.Count;save_files_changed=$false;game_acceptance='PENDING'} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $materialRelease 'installation_receipt.json') -Encoding utf8
Write-Output "Installed gameplay and material update; $($materialResolved.Count) files verified. Backup: $materialBackup"
