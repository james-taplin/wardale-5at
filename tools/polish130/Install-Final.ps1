$ErrorActionPreference='Stop'
$r='B:\GitHub repo\ccl_5AT';$proof="$r\reference\cp130_zfight\final";$stage="$r\build_out\polish130_complete";$target='B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT'
$receipt=Get-Content -Raw "$stage\candidate-receipt.json"|ConvertFrom-Json
foreach($pair in @(@('native_comparison','native-pilot.json'),@('native_serialization','serialization-checks.json'),@('native_controls','checks.json'),@('viewer','browser-validation.json'))){$j=Get-Content -Raw "$proof\$($pair[0])\$($pair[1])"|ConvertFrom-Json;if(!$j.status -or $j.status -in @('failed','running')){throw 'Required validation failed'}}
$visual=Get-Content -Raw "$proof\visual-review.json"|ConvertFrom-Json;if($visual.status -ne 'passed' -or $visual.candidate_sha256 -ne $receipt.candidate_sha256){throw 'Visual gate failed'}
$browser=Get-Content -Raw "$proof\viewer\browser-validation.json"|ConvertFrom-Json;if($browser.bundleSHA256 -ne $receipt.candidate_sha256){throw 'Viewer hash mismatch'}
if(Get-CimInstance Win32_Process -Filter "Name='DerailValley.exe'"){throw 'Game running; installation must wait'}
if((Get-FileHash "$target\ccl_bundle").Hash.ToLower() -ne $receipt.baseline_sha256){throw 'Installed baseline changed'}
if((Get-FileHash $receipt.candidate).Hash.ToLower() -ne $receipt.candidate_sha256){throw 'Candidate changed'}
$backup="$r\build_out\install_backup_130_20261027";if(Test-Path $backup){throw 'Backup already exists'}
New-Item -ItemType Directory -Path $backup|Out-Null;Copy-Item -LiteralPath $target -Destination "$backup\PROTO 5AT" -Recurse
$files=Get-ChildItem -LiteralPath $target -Recurse -File|ForEach-Object{$rel=$_.FullName.Substring($target.Length+1);$sha=(Get-FileHash $_.FullName).Hash;if($sha -ne (Get-FileHash -LiteralPath (Join-Path "$backup\PROTO 5AT" $rel)).Hash){throw 'Backup mismatch'};[pscustomobject]@{path=$rel;sha256=$sha}}
$files|ConvertTo-Json -Depth 4|Set-Content "$backup\files.json" -Encoding UTF8
$package=Split-Path $receipt.candidate -Parent;$info=Get-Content -Raw "$target\Info.json"|ConvertFrom-Json
$info.DisplayName='Wardale 5AT - Private Test 130 - Contact Fix';$info.Version='1.0.4-test130-strong';$info|ConvertTo-Json -Depth 10|Set-Content "$package\Info.json" -Encoding UTF8
@"
Private test130: water-glass seating and cab-floor overlap correction.
Bundle SHA256: $($receipt.candidate_sha256)
Five visual meshes corrected, floor AO rebaked and six rear dark-grey backings added. Existing controls, colliders and corrected explosion serialization retained.
Native validation and browser proof: $proof
Rollback: $backup\PROTO 5AT
No release package. Seats remain deferred. No live driving/VR acceptance claimed.
"@|Set-Content "$package\PRIVATE_TEST_NOTES.txt" -Encoding UTF8
Copy-Item -LiteralPath $receipt.candidate -Destination "$target\ccl_bundle.test130.pending"
if((Get-FileHash "$target\ccl_bundle.test130.pending").Hash.ToLower() -ne $receipt.candidate_sha256){throw 'Pending copy mismatch'}
Move-Item -LiteralPath "$target\ccl_bundle.test130.pending" -Destination "$target\ccl_bundle" -Force
foreach($name in @('Info.json','PRIVATE_TEST_NOTES.txt')){Copy-Item -LiteralPath "$package\$name" -Destination "$target\$name" -Force}
foreach($file in $files){if($file.path -notin @('ccl_bundle','Info.json','PRIVATE_TEST_NOTES.txt')){if((Get-FileHash (Join-Path $target $file.path)).Hash -ne $file.sha256){throw 'Unrelated file changed'}}}
if((Get-FileHash "$target\ccl_bundle").Hash.ToLower() -ne $receipt.candidate_sha256){throw 'Installed hash differs'}
[pscustomobject]@{status='installed_byte_verified';candidate_sha256=$receipt.candidate_sha256;installed_bundle="$target\ccl_bundle";version=$info.Version;backup="$backup\PROTO 5AT";unrelated_files_exact=$true;release_package_created=$false;utc=(Get-Date).ToUniversalTime().ToString('o')}|ConvertTo-Json|Set-Content "$proof\installation.json" -Encoding UTF8
Write-Output 'Private test130 installed and byte verified.'


