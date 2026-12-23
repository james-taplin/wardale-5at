param([switch]$Exterior,[switch]$Cubby)
$ErrorActionPreference='Stop'
$project=[IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$mods=[IO.Path]::GetFullPath('B:\SteamLibrary\steamapps\common\Derail Valley\Mods')
$release=Join-Path $project $(if($Cubby){'build_out\release097_cubby'}elseif($Exterior){'build_out\release097_exterior_gadgets'}else{'build_out\release097_gadgets'})
$archive=Join-Path $release 'Wardale 5AT 0.9.7.zip'
$package=Get-Content -LiteralPath (Join-Path $release 'package-validation.json') -Raw | ConvertFrom-Json
if((Get-FileHash -LiteralPath $archive).Hash -ne $package.sha256){throw 'ZIP hash changed.'}
if(Get-Process | Where-Object {$_.ProcessName -match 'Derail.?Valley'}){throw 'Close Derail Valley before installation.'}
$stamp=[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')
$backup=[IO.Path]::GetFullPath((Join-Path $project ('backups\install097-'+$stamp)))
$stage=[IO.Path]::GetFullPath((Join-Path $release ('install-stage-'+$stamp)))
$target=[IO.Path]::GetFullPath((Join-Path $mods 'PROTO 5AT'))
$companion=[IO.Path]::GetFullPath((Join-Path $mods 'Wardale 5AT Builtin Paints'))
foreach($path in @($target,$companion)){
 if(-not $path.StartsWith($mods+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Install target outside Mods.'}
 if((Split-Path $path -Parent) -ne $mods){throw 'Install target is not a direct mod folder.'}
 if((Test-Path -LiteralPath $path) -and ((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Unexpected linked mod folder.'}
}
if(-not $backup.StartsWith((Join-Path $project 'backups')+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Backup outside project.'}
if(-not $stage.StartsWith($release+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Stage outside release.'}
New-Item -ItemType Directory -Path $backup,$stage | Out-Null
Expand-Archive -LiteralPath $archive -DestinationPath $stage
$source=[IO.Path]::GetFullPath((Join-Path $stage 'Wardale 5AT'))
if(-not $source.StartsWith($stage+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Staged source outside stage.'}
$files=Get-ChildItem -LiteralPath $source -File -Recurse
if($files.Count -ne 35){throw 'Unexpected staged file count.'}
if((Get-FileHash -LiteralPath (Join-Path $source 'ccl_bundle')).Hash -ne $package.bundle_sha256){throw 'Staged bundle hash mismatch.'}
if(Get-Process | Where-Object {$_.ProcessName -match 'Derail.?Valley'}){throw 'Game started during staging.'}
$moved=@();$installed=$false
try{
 foreach($old in @($target,$companion)){
  if(Test-Path -LiteralPath $old){Move-Item -LiteralPath $old -Destination $backup;$moved+=$old}
 }
 Move-Item -LiteralPath $source -Destination $target
 $installed=$true
 $verified=@()
 foreach($file in $files){
  $relative=$file.FullName.Substring($source.Length+1)
  $expected=Join-Path (Join-Path $release 'Wardale 5AT') $relative
  $actual=Join-Path $target $relative
  $hash=(Get-FileHash -LiteralPath $actual).Hash
  if($hash -ne (Get-FileHash -LiteralPath $expected).Hash){throw ('Installed hash mismatch: '+$relative)}
  $verified+=@{path=$relative;sha256=$hash.ToLowerInvariant()}
 }
 if((Get-ChildItem -LiteralPath $target -File -Recurse).Count -ne 35){throw 'Unexpected installed file count.'}
 if(Test-Path -LiteralPath $companion){throw 'Old companion still in Mods.'}
 $info=Get-Content -LiteralPath (Join-Path $target 'Info.json') -Raw | ConvertFrom-Json
 if($info.Id -ne 'PROTO5AT' -or $info.Version -ne '0.9.7'){throw 'Installed identity mismatch.'}
 $receipt=@{installed_utc=[DateTime]::UtcNow.ToString('o');version=$info.Version;target=$target;backup=$backup;archive=$archive;archive_sha256=$package.sha256;files=$verified;game_launched=$false}
 $receipt | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $backup 'install-receipt.json') -Encoding UTF8
 $receipt | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $release 'installation-receipt.json') -Encoding UTF8
 Write-Output ('Installed '+$info.Version+'; verified '+$verified.Count+' files. Previous installed mod folders archived at '+$backup)
}catch{
 if($installed -and (Test-Path -LiteralPath $target)){Move-Item -LiteralPath $target -Destination (Join-Path $backup 'failed-candidate')}
 foreach($old in $moved){
  $saved=Join-Path $backup (Split-Path $old -Leaf)
  if((Test-Path -LiteralPath $saved) -and -not (Test-Path -LiteralPath $old)){Move-Item -LiteralPath $saved -Destination $old}
 }
 throw
}
