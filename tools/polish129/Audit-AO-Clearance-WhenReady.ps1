param([string[]]$SkipRegions=@())
$ErrorActionPreference='Stop'
$r='B:\GitHub repo\ccl_5AT'
$py='C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$regions=(Get-Content -Raw "$r\reference\cp129_polish\ao_clearance_v2\full\regions.json"|ConvertFrom-Json).regions
foreach($region in $regions){
 $name=$region.region;$folder="$r\reference\cp129_polish\ao_clearance_v2\full\$name"
 if($name -in $SkipRegions){continue}
 $existing="$folder\ao-coverage-review-corrected.json"
 if(!(Test-Path -LiteralPath $existing)){$existing="$folder\ao-coverage-review.json"}
 if(Test-Path -LiteralPath $existing){$j=Get-Content -Raw $existing|ConvertFrom-Json;if($j.status -eq 'passed_linear_AO_and_actual_base_coverage_requires_visual_mip_review' -and $j.receiver_pixel_centres_unbaked -eq 0 -and $j.base_flagged_area_m2 -eq 0){Write-Output "COVERAGE ALREADY ACCEPTED $name";continue}}
 while(!(Test-Path -LiteralPath "$folder\bake.json")){Start-Sleep -Seconds 30}
 & $py "$r\tools\ao129_clearance\audit128.py" --region $name
 if($LASTEXITCODE -ne 0){throw "Raw coverage audit failed: $name"}
 $review=Get-Content -Raw "$folder\ao-coverage-review.json"|ConvertFrom-Json
 if($review.status -ne 'passed_linear_AO_and_actual_base_coverage_requires_visual_mip_review' -or $review.receiver_pixel_centres_unbaked -ne 0){
  & 'B:\SteamLibrary\steamapps\common\Blender\blender.exe' -b --python "$r\tools\ao129_clearance\local_coverage_repair.py" -- --region $name
  if($LASTEXITCODE -ne 0){throw "Local coverage repair failed: $name"}
  $repair=Get-Content -Raw "$folder\local_repair.json"|ConvertFrom-Json
  if($repair.status -eq 'calibration_failed_no_corrected_outputs'){
   $failed="$folder\local_repair-bvh-failed.json"
   if(!(Test-Path -LiteralPath $failed)){Copy-Item -LiteralPath "$folder\local_repair.json" -Destination $failed}
   & 'B:\SteamLibrary\steamapps\common\Blender\blender.exe' -b --python "$r\tools\ao129_clearance\local_coverage_repair.py" -- --region $name --native-cycles --native-original-pixels --native-device CPU
   if($LASTEXITCODE -ne 0){throw "Native Cycles coverage repair failed: $name"}
  }
  & $py "$r\tools\ao129_clearance\audit128.py" --region $name --corrected
  if($LASTEXITCODE -ne 0){throw "Corrected coverage audit failed: $name"}
  $review=Get-Content -Raw "$folder\ao-coverage-review-corrected.json"|ConvertFrom-Json
 }
 if($review.status -ne 'passed_linear_AO_and_actual_base_coverage_requires_visual_mip_review' -or $review.receiver_pixel_centres_unbaked -ne 0){throw "Coverage still incomplete: $name"}
 Write-Output "COVERAGE ACCEPTED $name"
}
Write-Output 'ALL REQUESTED AO REGIONS AUDITED'

