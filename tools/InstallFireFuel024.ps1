# Install the sealed 0.2.4 pack only, preserving a verified 0.2.3 rollback.
$ErrorActionPreference='Stop'
$wardaleRoot=Split-Path $PSScriptRoot -Parent
$wardaleRelease=Join-Path $wardaleRoot 'build_out\release024_fire_window_fuel_cut_v3'
$wardaleCandidate=Join-Path $wardaleRelease 'Wardale 5AT'
$wardaleInstalled='B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT'
$wardaleNames=@('ccl_bundle','ccl_bundle.manifest','Info.json','Wardale 5AT','Wardale 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md')
function Assert-WardaleGameClosed {
    if(Get-Process -Name DerailValley -ErrorAction SilentlyContinue){throw 'Close Derail Valley before installation.'}
}
function Get-WardaleHashes([string]$folder){
    $result=@{}
    foreach($name in $wardaleNames){$result[$name]=(Get-FileHash -LiteralPath (Join-Path $folder $name) -Algorithm SHA256).Hash}
    return $result
}
function Assert-WardaleInventory([string]$folder){
    $actual=@(Get-ChildItem -LiteralPath $folder -Force)
    if($actual.Where({$_.PSIsContainer}).Count -or (Compare-Object ($actual.Name|Sort-Object) ($wardaleNames|Sort-Object))){throw "Unexpected pack inventory: $folder"}
}
function Assert-WardaleHashes([string]$folder,[hashtable]$expected){
    foreach($name in $expected.Keys){if((Get-FileHash -LiteralPath (Join-Path $folder $name) -Algorithm SHA256).Hash-ne $expected[$name]){throw "Pack hash mismatch: $folder\$name"}}
}
function Get-WardalePackageSnapshot([string]$folder){
    $files=@{};$exists=Test-Path -LiteralPath $folder
    if($exists){foreach($file in Get-ChildItem -LiteralPath $folder -File -Recurse -Force){$relative=$file.FullName.Substring($folder.Length+1);$files[$relative]=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()}}
    return [pscustomobject]@{exists=$exists;files=$files}
}
function Assert-WardalePackages($snapshots){
    foreach($entry in $snapshots.PSObject.Properties){
        $actual=Get-WardalePackageSnapshot $entry.Name;$expected=$entry.Value
        $expectedFiles=@($expected.files.PSObject.Properties)
        if($actual.exists-ne $expected.exists -or $actual.files.Count-ne $expectedFiles.Count){throw "Separate package inventory changed: $($entry.Name)"}
        foreach($row in $expectedFiles){if($actual.files[$row.Name]-ne $row.Value){throw "Separate package changed: $($entry.Name)\$($row.Name)"}}
    }
}
Assert-WardaleGameClosed
if(Get-Process -Name Unity -ErrorAction SilentlyContinue){throw 'Close Unity editors before installation.'}
Assert-WardaleInventory $wardaleInstalled
Assert-WardaleInventory $wardaleCandidate
$wardaleOld=Get-Content -Raw -LiteralPath (Join-Path $wardaleInstalled 'Info.json')|ConvertFrom-Json
$wardaleNew=Get-Content -Raw -LiteralPath (Join-Path $wardaleCandidate 'Info.json')|ConvertFrom-Json
if($wardaleOld.Id-ne 'PROTO5AT'-or $wardaleOld.Version-ne '0.2.3'){throw 'Installed pack differs from the expected 0.2.3 baseline.'}
if($wardaleNew.Id-ne 'PROTO5AT'-or $wardaleNew.Version-ne '0.2.4'){throw 'Candidate identity mismatch.'}
$wardaleAudit=Get-Content -Raw -LiteralPath (Join-Path $wardaleRelease 'release-validation.json')|ConvertFrom-Json
$wardaleManifest=Get-Content -Raw -LiteralPath (Join-Path $wardaleRelease 'release_manifest.json')|ConvertFrom-Json
$wardaleOldHashes=Get-WardaleHashes $wardaleInstalled
$wardaleNewHashes=Get-WardaleHashes $wardaleCandidate
if($wardaleAudit.failures-ne 0 -or $wardaleAudit.build-ne 1359 -or $wardaleAudit.catalogue-ne 32 -or $wardaleAudit.nativeLiveries-ne 71 -or $wardaleAudit.fireFuel-ne 50 -or $wardaleAudit.cabFuelRegression-ne 87 -or $wardaleAudit.exportSourceChecks-ne 96 -or $wardaleNewHashes['ccl_bundle']-ne $wardaleAudit.bundleSha256){throw 'Candidate does not match the passing release audit.'}
if($wardaleAudit.controlsMoved -or $wardaleAudit.existingTexturesChanged -or $wardaleAudit.heatChanged -or $wardaleAudit.truckMotionChanged){throw 'Candidate exceeds the authorized narrow patch.'}
if($wardaleManifest.version-ne '0.2.4'-or $wardaleManifest.files.Count-ne 9){throw 'Invalid sealed manifest.'}
foreach($row in $wardaleManifest.files){if($wardaleNames-notcontains $row.name-or $wardaleNewHashes[$row.name]-ne $row.sha256){throw 'Candidate differs from the sealed manifest.'}}
$wardaleBaseline=Get-Content -Raw -LiteralPath (Join-Path $wardaleRoot 'build_out\release023_nose_labels_names\installation_receipt.json')|ConvertFrom-Json
foreach($row in $wardaleBaseline.installedHashes.PSObject.Properties){if($wardaleOldHashes[$row.Name]-ne $row.Value){throw 'Installed 0.2.3 files have changed since their verified installation.'}}
$wardaleUntouched=Get-Content -Raw -LiteralPath (Join-Path $wardaleRoot 'reference\cp46_before_fire_window_fuel_cut\untouched_packages.json')|ConvertFrom-Json
Assert-WardalePackages $wardaleUntouched
# The separate truck session replaced the old interpolation package. Snapshot
# its current installed files as well, without adopting or modifying its build.
$wardaleVisualRoot='B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVLocoBogieVisuals'
$wardaleVisualSnapshot=Get-WardalePackageSnapshot $wardaleVisualRoot
$wardaleUntouched|Add-Member -MemberType NoteProperty -Name $wardaleVisualRoot -Value $wardaleVisualSnapshot -Force
$wardaleUntouched|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $wardaleRelease 'installation_untouched_packages.json') -Encoding utf8
$wardaleUntouched=Get-Content -Raw -LiteralPath (Join-Path $wardaleRelease 'installation_untouched_packages.json')|ConvertFrom-Json
Assert-WardalePackages $wardaleUntouched
$wardaleBackupRoot=[IO.Path]::GetFullPath((Join-Path $wardaleRoot 'build_out\install_backups'))
$wardaleBackup=[IO.Path]::GetFullPath((Join-Path $wardaleBackupRoot ('wardale024-from-0.2.3-'+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-fff'))))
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
    Assert-WardalePackages $wardaleUntouched
}catch{
    $wardaleFailure=$_
    foreach($name in $wardaleNames){Copy-Item -LiteralPath (Join-Path $wardaleBackup $name) -Destination (Join-Path $wardaleInstalled $name) -Force}
    Assert-WardaleHashes $wardaleInstalled $wardaleOldHashes
    throw "Install failed; verified 0.2.3 restored. $wardaleFailure"
}
$wardaleReceipt=[ordered]@{installedUtc=[DateTime]::UtcNow.ToString('o');version='0.2.4';previousVersion='0.2.3';destination=$wardaleInstalled;source=$wardaleCandidate;backup=$wardaleBackup;previousHashes=$wardaleOldHashes;installedHashes=$wardaleNewHashes;filesVerified=9;untouchedPackagesFile='installation_untouched_packages.json';savesModified=$false;gameWasClosed=$true;controlsMoved=$false;fireWindowPosition=@(0,1.94,-2.83);existingTexturesChanged=$false;wardaleBrakeCompanionVersion='0.1.1';heatChanged=$false;truckMotionChangedByThisRelease=$false;fuelCutRootCause=$wardaleAudit.fuelCutRootCause;inGameAcceptance=$wardaleAudit.inGameAcceptance}
$wardaleReceipt|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $wardaleRelease 'installation_receipt.json') -Encoding utf8
Write-Output 'Installed Wardale 5AT 0.2.4: nine pack hashes verified; control positions, separate skins and helper packages preserved.'
Write-Output "Verified 0.2.3 backup: $wardaleBackup"
