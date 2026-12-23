# Install only the validated 0.2.1 pack, preserving skins and saves.
$ErrorActionPreference='Stop'
$wardaleRoot=Split-Path $PSScriptRoot -Parent
$wardaleRelease=Join-Path $wardaleRoot 'build_out\release021_cab_motion'
$wardaleCandidate=Join-Path $wardaleRelease 'Wardale 5AT'
$wardaleInstalled='B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT'
$wardaleNames=@('ccl_bundle','ccl_bundle.manifest','Info.json','Wardale 5AT','Wardale 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md')
function Assert-WardaleGameClosed {if(Get-Process -Name DerailValley -ErrorAction SilentlyContinue){throw 'Close Derail Valley before installation.'}}
function Get-WardaleHashes([string]$folder){$result=@{};foreach($name in $wardaleNames){$result[$name]=(Get-FileHash -LiteralPath (Join-Path $folder $name) -Algorithm SHA256).Hash};return $result}
function Assert-WardaleInventory([string]$folder){$actual=@(Get-ChildItem -LiteralPath $folder -Force);if($actual.Where({$_.PSIsContainer}).Count -or (Compare-Object ($actual.Name|Sort-Object) ($wardaleNames|Sort-Object))){throw "Unexpected pack inventory: $folder"}}
function Assert-WardaleHashes([string]$folder,[hashtable]$expected){foreach($name in $expected.Keys){if((Get-FileHash -LiteralPath (Join-Path $folder $name) -Algorithm SHA256).Hash-ne $expected[$name]){throw "Pack hash mismatch: $folder\$name"}}}
Assert-WardaleGameClosed
Assert-WardaleInventory $wardaleInstalled
Assert-WardaleInventory $wardaleCandidate
$wardaleOld=Get-Content -Raw -LiteralPath (Join-Path $wardaleInstalled 'Info.json')|ConvertFrom-Json
$wardaleNew=Get-Content -Raw -LiteralPath (Join-Path $wardaleCandidate 'Info.json')|ConvertFrom-Json
if($wardaleOld.Id-ne 'PROTO5AT'-or $wardaleOld.Version-ne '0.2.0'){throw 'Installed pack differs from the expected 0.2.0 baseline.'}
if($wardaleNew.Id-ne 'PROTO5AT'-or $wardaleNew.Version-ne '0.2.1'){throw 'Candidate identity mismatch.'}
$wardaleAudit=Get-Content -Raw -LiteralPath (Join-Path $wardaleRelease 'release-validation.json')|ConvertFrom-Json
$wardaleManifest=Get-Content -Raw -LiteralPath (Join-Path $wardaleRelease 'release_manifest.json')|ConvertFrom-Json
$wardaleOldHashes=Get-WardaleHashes $wardaleInstalled
$wardaleNewHashes=Get-WardaleHashes $wardaleCandidate
if($wardaleAudit.failures-ne 0-or $wardaleAudit.total-ne 1525-or $wardaleNewHashes['ccl_bundle']-ne $wardaleAudit.bundleSha256){throw 'Candidate does not match the passing release audit.'}
if($wardaleManifest.version-ne '0.2.1'-or $wardaleManifest.files.Count-ne 9){throw 'Invalid sealed manifest.'}
foreach($row in $wardaleManifest.files){if($wardaleNames-notcontains $row.name-or $wardaleNewHashes[$row.name]-ne $row.sha256){throw 'Candidate differs from the sealed manifest.'}}
$wardaleBaseline=Get-Content -Raw -LiteralPath (Join-Path $wardaleRoot 'build_out\release020_wardale_catalogue\installation_receipt.json')|ConvertFrom-Json
foreach($row in $wardaleBaseline.installedHashes.PSObject.Properties){if($wardaleOldHashes[$row.Name]-ne $row.Value){throw 'Installed 0.2.0 files have changed since checkpoint 42.'}}
$wardaleSkinRoot='B:\SteamLibrary\steamapps\common\Derail Valley\Mods\5AT_Exterior_Liveries_4K'
$wardaleSkins=@(Get-ChildItem -LiteralPath $wardaleSkinRoot -File -Recurse|ForEach-Object{[pscustomobject]@{Path=$_.FullName;Hash=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash}})
$wardaleBackupRoot=[IO.Path]::GetFullPath((Join-Path $wardaleRoot 'build_out\install_backups'))
$wardaleBackup=[IO.Path]::GetFullPath((Join-Path $wardaleBackupRoot ('wardale021-from-0.2.0-'+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-fff'))))
if(-not $wardaleBackup.StartsWith($wardaleBackupRoot+'\',[StringComparison]::OrdinalIgnoreCase)-or(Test-Path -LiteralPath $wardaleBackup)){throw 'Invalid backup path.'}
New-Item -ItemType Directory -Path $wardaleBackup | Out-Null
foreach($name in $wardaleNames){Copy-Item -LiteralPath (Join-Path $wardaleInstalled $name) -Destination $wardaleBackup}
Assert-WardaleInventory $wardaleBackup
Assert-WardaleHashes $wardaleBackup $wardaleOldHashes
Assert-WardaleGameClosed
try{
    foreach($name in $wardaleNames){Copy-Item -LiteralPath (Join-Path $wardaleCandidate $name) -Destination (Join-Path $wardaleInstalled $name) -Force}
    Assert-WardaleInventory $wardaleInstalled
    Assert-WardaleHashes $wardaleInstalled $wardaleNewHashes
    foreach($row in $wardaleSkins){if((Get-FileHash -LiteralPath $row.Path -Algorithm SHA256).Hash-ne $row.Hash){throw 'Exterior skin hash changed.'}}
}catch{
    $wardaleFailure=$_
    foreach($name in $wardaleNames){Copy-Item -LiteralPath (Join-Path $wardaleBackup $name) -Destination (Join-Path $wardaleInstalled $name) -Force}
    Assert-WardaleHashes $wardaleInstalled $wardaleOldHashes
    throw "Install failed; verified 0.2.0 restored. $wardaleFailure"
}
$wardaleReceipt=[ordered]@{installedUtc=[DateTime]::UtcNow.ToString('o');version='0.2.1';previousVersion='0.2.0';destination=$wardaleInstalled;source=$wardaleCandidate;backup=$wardaleBackup;previousHashes=$wardaleOldHashes;installedHashes=$wardaleNewHashes;filesVerified=$wardaleNames.Count;skinFilesVerified=$wardaleSkins.Count;savesModified=$false;gameWasClosed=$true;inGameAcceptance='New 0.2.1 cab fixes pending';optionalSmoothingInstalled=$false;wardaleBrakeCompanionInstalled=$false}
$wardaleReceipt|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $wardaleRelease 'installation_receipt.json') -Encoding utf8
Write-Output "Installed Wardale 5AT 0.2.1: nine pack hashes verified, $($wardaleSkins.Count) unchanged skin files."
Write-Output "Verified 0.2.0 backup: $wardaleBackup"
