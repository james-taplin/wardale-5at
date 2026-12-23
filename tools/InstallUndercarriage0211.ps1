# Deploy only the sealed native undercarriage pack, with a verified 0.2.10 rollback.
$ErrorActionPreference='Stop'
$wardaleRoot=Split-Path $PSScriptRoot -Parent
$wardaleRelease=Join-Path $wardaleRoot 'build_out\release0211_undercarriage_final'
$wardaleCandidate=Join-Path $wardaleRelease 'Wardale 5AT'
$wardaleInstalled='B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT'
$wardaleNames=@('ccl_bundle','ccl_bundle.manifest','Info.json','Wardale 5AT','Wardale 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','License/license.json')
function Assert-WardaleClosed {
 if(Get-CimInstance Win32_Process -Filter "Name='DerailValley.exe' OR Name='Derail Valley.exe'"){throw 'Close Derail Valley before installation.'}
 if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'"|Where-Object{$_.CommandLine -and $_.CommandLine.Contains((Join-Path $wardaleRoot 'PROTO 5AT'))}){throw 'The project Editor is in use.'}
}
function Get-WardaleHashes([string]$folder){
 $rows=@{};foreach($name in $wardaleNames){$rows[$name]=(Get-FileHash -LiteralPath (Join-Path $folder $name) -Algorithm SHA256).Hash.ToLowerInvariant()};return $rows
}
function Assert-WardaleInventory([string]$folder){
 $actual=@(Get-ChildItem -LiteralPath $folder -File -Recurse -Force|ForEach-Object{$_.FullName.Substring($folder.Length+1).Replace('\','/')})
 if(Compare-Object ($actual|Sort-Object) ($wardaleNames|Sort-Object)){throw "Unexpected files: $folder"}
 $dirs=@(Get-ChildItem -LiteralPath $folder -Directory -Recurse -Force)
 if($dirs.Count-ne 1-or $dirs[0].Name-ne 'License'){throw "Unexpected directories: $folder"}
}
function Assert-WardaleHashes([string]$folder,[hashtable]$expected){
 foreach($name in $wardaleNames){if((Get-FileHash -LiteralPath (Join-Path $folder $name) -Algorithm SHA256).Hash.ToLowerInvariant()-ne $expected[$name]){throw "Hash mismatch: $folder\$name"}}
}
function Get-WardaleOtherSnapshot {
 $snapshot=[ordered]@{}
 $mods=Split-Path $wardaleInstalled -Parent
 $before=Get-Content -Raw -LiteralPath (Join-Path $wardaleRoot 'reference\cp51_before_tender_sides\packages_before_build.json')|ConvertFrom-Json
 $folders=@($before.PSObject.Properties.Name)+@(Get-ChildItem -LiteralPath $mods -Directory|Where-Object{$_.Name-match '5AT|Wardale|Bogie'}|ForEach-Object{$_.FullName})
 foreach($folder in $folders|Sort-Object -Unique){
  if([IO.Path]::GetFullPath($folder)-eq $wardaleInstalled){continue}
  $exists=Test-Path -LiteralPath $folder;$files=[ordered]@{}
  if($exists){foreach($file in Get-ChildItem -LiteralPath $folder -File -Recurse -Force){$files[$file.FullName.Substring($folder.Length+1)]=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()}}
  $snapshot[$folder]=[ordered]@{exists=$exists;files=$files}
 }
 return ($snapshot|ConvertTo-Json -Depth 8 -Compress)
}
Assert-WardaleClosed
Assert-WardaleInventory $wardaleInstalled
Assert-WardaleInventory $wardaleCandidate
$old=Get-Content -Raw -LiteralPath (Join-Path $wardaleInstalled 'Info.json')|ConvertFrom-Json
$new=Get-Content -Raw -LiteralPath (Join-Path $wardaleCandidate 'Info.json')|ConvertFrom-Json
if($old.Id-ne 'PROTO5AT'-or $old.Version-ne '0.2.10'){throw 'Installed pack is not the expected 0.2.10.'}
if($new.Id-ne 'PROTO5AT'-or $new.Version-ne '0.2.11'-or $new.AssemblyName-or $new.EntryMethod){throw 'Candidate is not the verified native CCL pack.'}
if(Compare-Object ($new.Requirements|Sort-Object) (@('DVCustomCarLoader','DVCustomLicenses')|Sort-Object)){throw 'Unexpected dependencies.'}
foreach($dependency in @(@('DVCustomCarLoader','DVCustomCarLoader'),@('DVCustomLicences','DVCustomLicenses'))){
 $info=Get-Content -Raw -LiteralPath (Join-Path (Split-Path $wardaleInstalled -Parent) ($dependency[0]+'\Info.json'))|ConvertFrom-Json
 if($info.Id-ne $dependency[1]){throw 'Required dependency is missing.'}
}
$validation=Get-Content -Raw -LiteralPath (Join-Path $wardaleRelease 'release-validation.json')|ConvertFrom-Json
$manifest=Get-Content -Raw -LiteralPath (Join-Path $wardaleRelease 'release_manifest.json')|ConvertFrom-Json
$package=Get-Content -Raw -LiteralPath (Join-Path $wardaleRelease 'package-receipt.json')|ConvertFrom-Json
$previous=Get-Content -Raw -LiteralPath (Join-Path $wardaleRoot 'build_out\release0210_model_panel_paint_final\installation_receipt.json')|ConvertFrom-Json
$oldHashes=Get-WardaleHashes $wardaleInstalled;$newHashes=Get-WardaleHashes $wardaleCandidate
if($previous.version-ne '0.2.10'-or @($previous.installedHashes.PSObject.Properties).Count-ne 10){throw 'Missing verified baseline receipt.'}
foreach($row in $previous.installedHashes.PSObject.Properties){if($oldHashes[$row.Name]-ne $row.Value.ToLowerInvariant()){throw 'Installed baseline has changed.'}}
if($validation.version-ne '0.2.11'-or $validation.failures-ne 0-or $validation.bundleSha256-ne 'b9008920a20d3db3135a092f736f3fbe7b33c17425d0bf6336406009fe44b17d'-or $newHashes['ccl_bundle']-ne $validation.bundleSha256){throw 'Candidate is not the final passing export.'}
foreach($key in @('build','catalogue','nativeLiveries','career','nativeBrakes','geometry','panelPaint','exportSourceChecks','tyreFit','wheelLodFit')){if($validation.$key-lt 1){throw "Missing validation: $key"}}
if($validation.physicsChanged-or $validation.brakeForceChanged-or $validation.brakeHeatChanged-or $validation.runtimeDllAdded-or $validation.existingTexturesChanged-or $validation.newUvChannels){throw 'Candidate exceeds the undercarriage scope.'}
if(-not $validation.wheelContactGeometryRetainedAtAllLods-or (Compare-Object ($validation.nativePaints|Sort-Object) (@('DVRT','DVRT_New')|Sort-Object))){throw 'Missing verified wheel/paint contract.'}
if($manifest.version-ne '0.2.11'-or $manifest.files.Count-ne 10){throw 'Missing sealed manifest.'}
foreach($row in $manifest.files){if($wardaleNames-notcontains $row.name-or $newHashes[$row.name]-ne $row.sha256){throw 'Candidate does not match its manifest.'}}
if($package.version-ne '0.2.11'-or $package.archiveFilesVerified-ne 10-or (Get-FileHash -LiteralPath $package.path -Algorithm SHA256).Hash.ToLowerInvariant()-ne $package.sha256){throw 'Archive does not match its verified receipt.'}
if(Test-Path -LiteralPath (Join-Path $wardaleRelease 'installation_receipt.json')){throw 'An installation receipt already exists; do not overwrite it.'}
$others=Get-WardaleOtherSnapshot
[IO.File]::WriteAllText((Join-Path $wardaleRelease 'installation_untouched_packages.json'),$others)
$backupRoot=[IO.Path]::GetFullPath((Join-Path $wardaleRoot 'build_out\install_backups'))
$backup=[IO.Path]::GetFullPath((Join-Path $backupRoot ('wardale0211-from-0.2.10-'+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-fff'))))
if(-not $backup.StartsWith($backupRoot+'\',[StringComparison]::OrdinalIgnoreCase)-or(Test-Path -LiteralPath $backup)){throw 'Invalid backup path.'}
New-Item -ItemType Directory -Path (Join-Path $backup 'License') -Force|Out-Null
foreach($name in $wardaleNames){Copy-Item -LiteralPath (Join-Path $wardaleInstalled $name) -Destination (Join-Path $backup $name)}
Assert-WardaleInventory $backup
Assert-WardaleHashes $backup $oldHashes
Assert-WardaleClosed
Assert-WardaleHashes $wardaleInstalled $oldHashes
try{
 foreach($name in $wardaleNames){Copy-Item -LiteralPath (Join-Path $wardaleCandidate $name) -Destination (Join-Path $wardaleInstalled $name) -Force}
 Assert-WardaleInventory $wardaleInstalled
 Assert-WardaleHashes $wardaleInstalled $newHashes
 if((Get-WardaleOtherSnapshot)-ne $others){throw 'A separate package changed during deployment.'}
 $receipt=[ordered]@{version='0.2.11';previousVersion='0.2.10';installedUtc=[DateTime]::UtcNow.ToString('o');destination=$wardaleInstalled;source=$wardaleCandidate;backup=$backup;filesVerified=10;previousHashes=$oldHashes;installedHashes=$newHashes;bundleSha256=$newHashes['ccl_bundle'];gameWasClosed=$true;savesModified=$false;physicsChanged=$false;brakeForceChanged=$false;brakeHeatChanged=$false;runtimeDllAdded=$false;nativePaints=@('DVRT','DVRT_New');untouchedPackagesFile='installation_untouched_packages.json';liveAcceptance=$validation.liveAcceptance}
 $receipt|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $wardaleRelease 'installation_receipt.json') -Encoding utf8
}catch{
 $failure=$_
 foreach($name in $wardaleNames){Copy-Item -LiteralPath (Join-Path $backup $name) -Destination (Join-Path $wardaleInstalled $name) -Force}
 Assert-WardaleInventory $wardaleInstalled
 Assert-WardaleHashes $wardaleInstalled $oldHashes
 throw "Deployment failed; verified 0.2.10 restored. $failure"
}
Write-Output 'Installed Wardale 5AT 0.2.11; all ten pack hashes verified, separate packages preserved.'
Write-Output "Verified 0.2.10 rollback: $backup"
