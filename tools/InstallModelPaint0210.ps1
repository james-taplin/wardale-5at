# Install the model/standard repaint patch with a verified ten-file 0.2.9 rollback.
$ErrorActionPreference='Stop'
$wardaleRoot=Split-Path $PSScriptRoot -Parent
$wardaleRelease=Join-Path $wardaleRoot 'build_out\release0210_model_panel_paint_final'
$wardaleCandidate=Join-Path $wardaleRelease 'Wardale 5AT'
$wardaleInstalled='B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT'
$wardaleBaseNames=@('ccl_bundle','ccl_bundle.manifest','Info.json','Wardale 5AT','Wardale 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md')
$wardaleBaseNames+=@('License/license.json')
$wardaleNewNames=$wardaleBaseNames
function Assert-WardaleGameClosed {
    if(Get-CimInstance Win32_Process -Filter "Name='DerailValley.exe'"){throw 'Close Derail Valley before installation.'}
}
function Get-WardaleHashes([string]$folder,[string[]]$names){
    $result=@{}
    foreach($name in $names){$result[$name]=(Get-FileHash -LiteralPath (Join-Path $folder $name) -Algorithm SHA256).Hash.ToLowerInvariant()}
    return $result
}
function Assert-WardaleInventory([string]$folder,[string[]]$names){
    $actual=@(Get-ChildItem -LiteralPath $folder -File -Recurse -Force|ForEach-Object{$_.FullName.Substring($folder.Length+1).Replace('\','/')})
    if(Compare-Object ($actual|Sort-Object) ($names|Sort-Object)){throw "Unexpected pack files: $folder"}
    $dirs=@(Get-ChildItem -LiteralPath $folder -Directory -Recurse -Force)
    $expectedDirs=if($names.Count-eq 10){@('License')}else{@()}
    if($dirs.Count-ne $expectedDirs.Count-or ($dirs|Where-Object{$_.Name-notin $expectedDirs})){throw "Unexpected pack directories: $folder"}
}
function Assert-WardaleHashes([string]$folder,[hashtable]$expected){
    foreach($name in $expected.Keys){if((Get-FileHash -LiteralPath (Join-Path $folder $name) -Algorithm SHA256).Hash.ToLowerInvariant()-ne $expected[$name]){throw "Pack hash mismatch: $folder\$name"}}
}
function Get-WardalePackageSnapshot([string]$folder){
    $files=@{};$exists=Test-Path -LiteralPath $folder
    if($exists){foreach($file in Get-ChildItem -LiteralPath $folder -File -Recurse -Force){$files[$file.FullName.Substring($folder.Length+1)]=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()}}
    return [pscustomobject]@{exists=$exists;files=$files}
}
function Assert-WardalePackages($snapshots){
    foreach($entry in $snapshots.PSObject.Properties){
        $actual=Get-WardalePackageSnapshot $entry.Name;$expected=$entry.Value
        $expectedFiles=@($expected.files.PSObject.Properties)
        if($actual.exists-ne $expected.exists-or $actual.files.Count-ne $expectedFiles.Count){throw "Separate package inventory changed: $($entry.Name)"}
        foreach($row in $expectedFiles){if($actual.files[$row.Name]-ne $row.Value){throw "Separate package changed: $($entry.Name)\$($row.Name)"}}
    }
}
Assert-WardaleGameClosed
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'"|Where-Object{$_.CommandLine -and $_.CommandLine.Contains((Join-Path $wardaleRoot 'PROTO 5AT'))}){throw 'Close the Unity editor before installation.'}
Assert-WardaleInventory $wardaleInstalled $wardaleBaseNames
Assert-WardaleInventory $wardaleCandidate $wardaleNewNames
$wardaleOld=Get-Content -Raw -LiteralPath (Join-Path $wardaleInstalled 'Info.json')|ConvertFrom-Json
$wardaleNew=Get-Content -Raw -LiteralPath (Join-Path $wardaleCandidate 'Info.json')|ConvertFrom-Json
if($wardaleOld.Id-ne 'PROTO5AT'-or $wardaleOld.Version-ne '0.2.9'){throw 'Installed pack differs from expected 0.2.9.'}
if($wardaleNew.Id-ne 'PROTO5AT'-or $wardaleNew.Version-ne '0.2.10'-or $wardaleNew.AssemblyName-or $wardaleNew.EntryMethod){throw 'Invalid CCL-only candidate identity.'}
if(Compare-Object ($wardaleNew.Requirements|Sort-Object) (@('DVCustomCarLoader','DVCustomLicenses')|Sort-Object)){throw 'Unexpected dependencies.'}
foreach($dependency in @(@('DVCustomCarLoader','DVCustomCarLoader'),@('DVCustomLicences','DVCustomLicenses'))){
    $dependencyInfo=Get-Content -Raw -LiteralPath (Join-Path (Split-Path $wardaleInstalled -Parent) ($dependency[0]+'\Info.json'))|ConvertFrom-Json
    if($dependencyInfo.Id-ne $dependency[1]){throw 'Required dependency not installed with expected ID.'}
}
$wardaleAudit=Get-Content -Raw -LiteralPath (Join-Path $wardaleRelease 'release-validation.json')|ConvertFrom-Json
$wardaleManifest=Get-Content -Raw -LiteralPath (Join-Path $wardaleRelease 'release_manifest.json')|ConvertFrom-Json
$wardaleOldHashes=Get-WardaleHashes $wardaleInstalled $wardaleBaseNames
$wardaleNewHashes=Get-WardaleHashes $wardaleCandidate $wardaleNewNames
if($wardaleAudit.failures-ne 0-or $wardaleAudit.build-ne 1375-or $wardaleAudit.catalogue-ne 32-or $wardaleAudit.nativeLiveries-ne 54-or $wardaleAudit.career-ne 16-or $wardaleAudit.panelPaint-lt 163-or $wardaleAudit.paintBaseline-ne 35-or $wardaleAudit.geometry-lt 24-or $wardaleAudit.exportSourceChecks-lt 100-or $wardaleNewHashes['ccl_bundle']-ne $wardaleAudit.bundleSha256){throw 'Candidate lacks the passing sealed audit.'}
if($wardaleAudit.controlsMoved-or $wardaleAudit.physicsChanged-or $wardaleAudit.existingTexturesChanged-or $wardaleAudit.runtimeDllAdded-or $wardaleAudit.repaintCommandChanged-or $wardaleAudit.passengerTracksUsed-or $wardaleAudit.licenseArtwork){throw 'Candidate exceeds the authorized model/standard repaint scope.'}
if(-not $wardaleAudit.modelMeshChanged-or -not $wardaleAudit.canonicalPaintFallback-or $wardaleAudit.nativePaints.Count-ne 2-or (Compare-Object ($wardaleAudit.nativePaints|Sort-Object) (@('DVRT','DVRT_New')|Sort-Object))){throw 'Missing requested model/repaint correction.'}
if($wardaleAudit.licensePrice-ne 75000-or $wardaleAudit.consistPrice-ne 200000){throw 'Unexpected career prices.'}
if($wardaleManifest.version-ne '0.2.10'-or $wardaleManifest.files.Count-ne 10){throw 'Invalid sealed manifest.'}
foreach($row in $wardaleManifest.files){if($wardaleNewNames-notcontains $row.name-or $wardaleNewHashes[$row.name]-ne $row.sha256){throw 'Candidate differs from sealed manifest.'}}
$wardaleBaseline=Get-Content -Raw -LiteralPath (Join-Path $wardaleRoot 'build_out\release029_tender_sides_paints\installation_receipt.json')|ConvertFrom-Json
foreach($row in $wardaleBaseline.installedHashes.PSObject.Properties){if($wardaleOldHashes[$row.Name]-ne $row.Value.ToLowerInvariant()){throw 'Installed 0.2.9 files have changed since verified installation.'}}
# Snapshot other sessions' current packages at deployment time, not their older builds.
$wardaleBefore=Get-Content -Raw -LiteralPath (Join-Path $wardaleRoot 'reference\cp51_before_tender_sides\packages_before_build.json')|ConvertFrom-Json
$wardaleSeparate=[ordered]@{}
foreach($entry in $wardaleBefore.PSObject.Properties){if([IO.Path]::GetFullPath($entry.Name)-ne $wardaleInstalled){$wardaleSeparate[$entry.Name]=Get-WardalePackageSnapshot $entry.Name}}
# Include current repaint packages created by the independent skin session.
foreach($wardaleSkin in Get-ChildItem -LiteralPath (Split-Path $wardaleInstalled -Parent) -Directory -Filter '5AT*'){
    $wardaleSeparate[$wardaleSkin.FullName]=Get-WardalePackageSnapshot $wardaleSkin.FullName
}
$wardaleSeparate|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $wardaleRelease 'installation_untouched_packages.json') -Encoding utf8
$wardaleSeparate=Get-Content -Raw -LiteralPath (Join-Path $wardaleRelease 'installation_untouched_packages.json')|ConvertFrom-Json
Assert-WardalePackages $wardaleSeparate
$wardaleBackupRoot=[IO.Path]::GetFullPath((Join-Path $wardaleRoot 'build_out\install_backups'))
$wardaleBackup=[IO.Path]::GetFullPath((Join-Path $wardaleBackupRoot ('wardale0210-from-0.2.9-'+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-fff'))))
if(-not $wardaleBackup.StartsWith($wardaleBackupRoot+'\',[StringComparison]::OrdinalIgnoreCase)-or(Test-Path -LiteralPath $wardaleBackup)){throw 'Invalid backup path.'}
New-Item -ItemType Directory -Path $wardaleBackup | Out-Null
New-Item -ItemType Directory -Path (Join-Path $wardaleBackup 'License') | Out-Null
foreach($name in $wardaleBaseNames){Copy-Item -LiteralPath (Join-Path $wardaleInstalled $name) -Destination (Join-Path $wardaleBackup $name)}
Assert-WardaleInventory $wardaleBackup $wardaleBaseNames
Assert-WardaleHashes $wardaleBackup $wardaleOldHashes
Assert-WardaleGameClosed
try{
    New-Item -ItemType Directory -Path (Join-Path $wardaleInstalled 'License') -Force | Out-Null
    foreach($name in $wardaleNewNames){Copy-Item -LiteralPath (Join-Path $wardaleCandidate $name) -Destination (Join-Path $wardaleInstalled $name) -Force}
    Assert-WardaleInventory $wardaleInstalled $wardaleNewNames
    Assert-WardaleHashes $wardaleInstalled $wardaleNewHashes
    Assert-WardalePackages $wardaleSeparate
}catch{
    $wardaleFailure=$_
    foreach($name in $wardaleBaseNames){Copy-Item -LiteralPath (Join-Path $wardaleBackup $name) -Destination (Join-Path $wardaleInstalled $name) -Force}
    Assert-WardaleInventory $wardaleInstalled $wardaleBaseNames
    Assert-WardaleHashes $wardaleInstalled $wardaleOldHashes
    throw "Install failed; verified 0.2.9 restored. $wardaleFailure"
}
$wardaleReceipt=[ordered]@{installedUtc=[DateTime]::UtcNow.ToString('o');version='0.2.10';previousVersion='0.2.9';destination=$wardaleInstalled;source=$wardaleCandidate;backup=$wardaleBackup;previousHashes=$wardaleOldHashes;installedHashes=$wardaleNewHashes;filesVerified=10;untouchedPackagesFile='installation_untouched_packages.json';savesModified=$false;gameWasClosed=$true;controlsMoved=$false;fireWindowMoved=$false;playerCollisionAdded=$false;rearDoorColliderRetained=$true;tenderMeshChanged=$false;modelMeshChanged=$true;whistleMountAdded=$true;canonicalPaintFallback=$true;nativePaints=$wardaleAudit.nativePaints;existingTexturesChanged=$false;heatChanged=$false;physicsChanged=$false;runtimeDllAdded=$false;licenseArtwork=$false;licensePrice=75000;enginePrice=160000;tenderPrice=40000;consistPrice=200000;passengerTracksUsed=$false;spawnRadioEntries=$wardaleAudit.spawnRadioEntries;catalogueRegistrations=2;inGameAcceptance=$wardaleAudit.inGameAcceptance}
$wardaleReceipt|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $wardaleRelease 'installation_receipt.json') -Encoding utf8
Write-Output 'Installed Wardale 5AT 0.2.10: ten pack hashes verified; whistle mounting, rod/pin clearance, smooth nose shading and standard blue/black repaint fallback. Separate mods/settings, skins and saves preserved.'
Write-Output "Verified 0.2.9 backup: $wardaleBackup"
