# Installs only the sealed 0.2.0 car pack; no save or exterior-skin changes.
$ErrorActionPreference = 'Stop'
$wardaleRoot = Split-Path $PSScriptRoot -Parent
$wardaleRelease = Join-Path $wardaleRoot 'build_out\release020_wardale_catalogue'
$wardaleCandidate = Join-Path $wardaleRelease 'Wardale 5AT'
$wardaleInstalled = 'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT'
$wardaleOldNames = @('ccl_bundle','ccl_bundle.manifest','Info.json','PROTO 5AT','PROTO 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md')
$wardaleNewNames = @('ccl_bundle','ccl_bundle.manifest','Info.json','Wardale 5AT','Wardale 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md')

function Assert-WardaleGameClosed {
    if (Get-Process -Name DerailValley -ErrorAction SilentlyContinue) { throw 'Close Derail Valley before installation.' }
}
function Get-WardaleHashes([string]$folder) {
    $result = @{}
    foreach ($file in Get-ChildItem -LiteralPath $folder -File) { $result[$file.Name] = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash }
    return $result
}
function Assert-WardaleInventory([string]$folder, [string[]]$expected) {
    $actual = @(Get-ChildItem -LiteralPath $folder -Force)
    if ($actual.Where({ $_.PSIsContainer }).Count -ne 0 -or (Compare-Object ($actual.Name | Sort-Object) ($expected | Sort-Object))) { throw "Unexpected files in $folder; refusing a partial replacement." }
}
function Assert-WardaleHashes([string]$folder, [hashtable]$expected) {
    foreach ($name in $expected.Keys) {
        $path = Join-Path $folder $name
        if (-not (Test-Path -LiteralPath $path) -or (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $expected[$name]) { throw "Hash verification failed: $path" }
    }
}

Assert-WardaleGameClosed
Assert-WardaleInventory $wardaleInstalled $wardaleOldNames
Assert-WardaleInventory $wardaleCandidate $wardaleNewNames
$wardaleOldInfo = Get-Content -Raw -LiteralPath (Join-Path $wardaleInstalled 'Info.json') | ConvertFrom-Json
$wardaleNewInfo = Get-Content -Raw -LiteralPath (Join-Path $wardaleCandidate 'Info.json') | ConvertFrom-Json
if ($wardaleOldInfo.Id -ne 'PROTO5AT' -or $wardaleOldInfo.Version -ne '0.1.28') { throw 'Installed pack is no longer the expected 0.1.28 baseline.' }
if ($wardaleNewInfo.Id -ne 'PROTO5AT' -or $wardaleNewInfo.Version -ne '0.2.0' -or $wardaleNewInfo.DisplayName -ne 'Wardale 5AT') { throw 'Candidate identity mismatch.' }
$wardaleChecks = Get-Content -Raw -LiteralPath (Join-Path $wardaleRelease 'release-validation.json') | ConvertFrom-Json
$wardaleOldHashes = Get-WardaleHashes $wardaleInstalled
$wardaleNewHashes = Get-WardaleHashes $wardaleCandidate
if ($wardaleChecks.failures -ne 0 -or $wardaleChecks.total -ne 1606 -or $wardaleNewHashes['ccl_bundle'] -ne $wardaleChecks.bundleSha256) { throw 'Candidate does not match the validated release.' }
$wardaleBaseline = Get-Content -Raw -LiteralPath (Join-Path $wardaleRelease 'installed-0.1.28-before.json') | ConvertFrom-Json
foreach ($entry in $wardaleBaseline) {
    if ((Get-FileHash -LiteralPath $entry.Path -Algorithm SHA256).Hash -ne $entry.Hash) { throw 'Installed baseline has changed since the release was staged.' }
}

$wardaleSkinRoot = 'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\5AT_Exterior_Liveries_4K'
$wardaleSkins = @()
if (Test-Path -LiteralPath $wardaleSkinRoot) {
    $wardaleSkins = @(Get-ChildItem -LiteralPath $wardaleSkinRoot -File -Recurse | ForEach-Object { [pscustomobject]@{Path=$_.FullName;Hash=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash} })
}
$wardaleBackupRoot = [IO.Path]::GetFullPath((Join-Path $wardaleRoot 'build_out\install_backups'))
$wardaleBackup = [IO.Path]::GetFullPath((Join-Path $wardaleBackupRoot ('wardale020-from-0.1.28-' + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-fff'))))
if (-not $wardaleBackup.StartsWith($wardaleBackupRoot + '\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Invalid backup path.' }
New-Item -ItemType Directory -Path $wardaleBackup -Force | Out-Null
foreach ($name in $wardaleOldNames) { Copy-Item -LiteralPath (Join-Path $wardaleInstalled $name) -Destination $wardaleBackup }
Assert-WardaleInventory $wardaleBackup $wardaleOldNames
Assert-WardaleHashes $wardaleBackup $wardaleOldHashes

# All removal targets are individual known files in the explicitly named pack.
# The installed directory remains at its established path for compatibility.
Assert-WardaleGameClosed
try {
    foreach ($name in $wardaleNewNames) { Copy-Item -LiteralPath (Join-Path $wardaleCandidate $name) -Destination (Join-Path $wardaleInstalled $name) -Force }
    Assert-WardaleHashes $wardaleInstalled $wardaleNewHashes
    foreach ($name in @('PROTO 5AT','PROTO 5AT.manifest')) { Remove-Item -LiteralPath (Join-Path $wardaleInstalled $name) }
    Assert-WardaleInventory $wardaleInstalled $wardaleNewNames
    foreach ($entry in $wardaleSkins) { if ((Get-FileHash -LiteralPath $entry.Path -Algorithm SHA256).Hash -ne $entry.Hash) { throw 'Exterior skin verification failed.' } }
} catch {
    $wardaleFailure = $_
    foreach ($name in @('Wardale 5AT','Wardale 5AT.manifest')) {
        $path = Join-Path $wardaleInstalled $name
        if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path }
    }
    foreach ($name in $wardaleOldNames) { Copy-Item -LiteralPath (Join-Path $wardaleBackup $name) -Destination (Join-Path $wardaleInstalled $name) -Force }
    Assert-WardaleInventory $wardaleInstalled $wardaleOldNames
    Assert-WardaleHashes $wardaleInstalled $wardaleOldHashes
    throw "Installation failed; 0.1.28 restored. $wardaleFailure"
}
$wardaleReceipt = [ordered]@{
    installedUtc=[DateTime]::UtcNow.ToString('o'); version='0.2.0'; displayName='Wardale 5AT';
    destination=$wardaleInstalled; source=$wardaleCandidate; backup=$wardaleBackup;
    previousVersion='0.1.28'; previousHashes=$wardaleOldHashes; installedHashes=$wardaleNewHashes;
    filesVerified=$wardaleNewHashes.Count; skinFilesVerified=$wardaleSkins.Count;
    savesModified=$false; gameWasClosed=$true; inGameAcceptance='Pending'
}
$wardaleReceipt | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $wardaleRelease 'installation_receipt.json') -Encoding UTF8
Write-Output ('Installed Wardale 5AT 0.2.0: ' + $wardaleNewHashes.Count + ' file hashes matched.')
Write-Output ('Exterior skins unchanged: ' + $wardaleSkins.Count + ' file hashes matched.')
Write-Output ('0.1.28 backup: ' + $wardaleBackup)
