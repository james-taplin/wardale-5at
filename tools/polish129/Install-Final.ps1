$ErrorActionPreference='Stop'
$r='B:\GitHub repo\ccl_5AT';$stage="$r\build_out\polish129_ao_final";$target='B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT';$proof="$r\reference\cp129_polish"
$receipt=Get-Content -Raw "$stage\candidate-receipt.json"|ConvertFrom-Json
$visual=Get-Content -Raw "$proof\visual-final-review.json"|ConvertFrom-Json
$browser=Get-Content -Raw "$proof\viewer_final\browser-validation.json"|ConvertFrom-Json
if($visual.status -ne 'passed_static_visual_review' -or $visual.candidate_sha256 -ne $receipt.candidate_sha256){throw 'Final visual review missing or stale'}
if($browser.status -ne 'passed' -or $browser.bundleSHA256 -ne $receipt.candidate_sha256){throw 'Viewer validation missing or stale'}
foreach($entry in @(@('native_final_serialization','serialization-checks.json'),@('native_final_controls','checks.json'),@('native_final_contracts','native-contracts.json'),@('native_final_repair','repair-contracts.json'),@('native_final_optional','native-skin-review.json'))){
 $check=Get-Content -Raw "$proof\$($entry[0])\$($entry[1])"|ConvertFrom-Json
 if(!$check.status -or $check.status -eq 'failed' -or $check.status -eq 'running'){throw "Native validation incomplete: $($entry[0])"}
}
if($receipt.regions.Count -ne 12){throw 'Fresh AO export does not contain all twelve regions'}
if(Get-CimInstance Win32_Process -Filter "Name='DerailValley.exe'"){throw 'Game is running; installation waits for it to close'}
$backup=Get-Content -Raw "$r\build_out\install_backup_129_20261027\backup-receipt.json"|ConvertFrom-Json
foreach($file in $backup.files){if((Get-FileHash -LiteralPath (Join-Path $target $file.path) -Algorithm SHA256).Hash -ne $file.sha256){throw "Installed file changed since backup: $($file.path)"}}
if((Get-FileHash -LiteralPath $receipt.candidate -Algorithm SHA256).Hash.ToLower() -ne $receipt.candidate_sha256){throw 'Candidate hash changed'}
$package=Split-Path $receipt.candidate -Parent;$info=Get-Content -Raw "$package\Info.json"|ConvertFrom-Json
if($info.Id -ne 'PROTO5AT' -or $info.AssemblyName -ne 'Wardale5ATPaints.dll'){throw 'Unexpected native identity/loader'}
$info.DisplayName='Wardale 5AT - Private Test 129 - Strong AO';$info.Version='1.0.3-test129-strong'
$info|ConvertTo-Json -Depth 10|Set-Content -Encoding UTF8 "$package\Info.json"
$notes=@"
Wardale 5AT private polish129 test - NOT a public release package.
Bundle SHA256: $($receipt.candidate_sha256)
Fresh twelve-region geometry AO, strength1.0. Exact CP128 ancestry.
Corrected water-gauge drains enter behind backhead cladding; COMP ON and labels clear.
Explosion groups synchronized: removed CP127 ports excluded; three existing tread-cap registrations restored; final 408 / 408.
Native static control, gauge, MAIN, coupling, repair, paint and AO checks recorded in:
$proof
Viewer: B:\GitHub repo\ccl_5AT\reviews\5AT Interactive 3D Review\review129.html
Seats/brackets/footrests remain absent; seat restoration is a separate reviewed change.
Live driving, continuous motion, VR and measured performance are not claimed.
Rollback: $($backup.backup)
Existing loader DLL, built-in paint files and optional skin pack retained.
"@
$notes|Set-Content -Encoding UTF8 "$package\PRIVATE_TEST_NOTES.txt"
Copy-Item -LiteralPath $receipt.candidate -Destination "$target\ccl_bundle.polish129.pending"
if((Get-FileHash -LiteralPath "$target\ccl_bundle.polish129.pending" -Algorithm SHA256).Hash.ToLower() -ne $receipt.candidate_sha256){throw 'Pending install copy hash differs'}
Move-Item -LiteralPath "$target\ccl_bundle.polish129.pending" -Destination "$target\ccl_bundle" -Force
foreach($file in @('Info.json','PRIVATE_TEST_NOTES.txt')){Copy-Item -LiteralPath "$package\$file" -Destination "$target\$file" -Force}
if((Get-FileHash -LiteralPath "$target\ccl_bundle" -Algorithm SHA256).Hash.ToLower() -ne $receipt.candidate_sha256){throw 'Installed bundle hash differs'}
foreach($file in $backup.files){if($file.path -notin @('ccl_bundle','Info.json','PRIVATE_TEST_NOTES.txt')){if((Get-FileHash -LiteralPath (Join-Path $target $file.path) -Algorithm SHA256).Hash -ne $file.sha256){throw "Unrelated installed file changed: $($file.path)"}}}
[pscustomobject]@{status='installed_byte_verified';candidate=$receipt.candidate;candidate_sha256=$receipt.candidate_sha256;installed_bundle="$target\ccl_bundle";version=$info.Version;backup=$backup.backup;game_closed=$true;unrelated_installed_files_exact=$true;release_package_created=$false;utc=(Get-Date).ToUniversalTime().ToString('o')}|ConvertTo-Json|Set-Content -Encoding UTF8 "$stage\installation-receipt.json"
Write-Output 'Installed private polish129 candidate; byte verification passed; no release package created.'
