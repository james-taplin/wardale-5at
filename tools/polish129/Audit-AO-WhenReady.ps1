$ErrorActionPreference='Stop'
$r='B:\GitHub repo\ccl_5AT'
$py='C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$regions=(Get-Content -Raw "$r\reference\cp129_polish\ao\full\regions.json"|ConvertFrom-Json).regions
foreach($region in $regions){
 $name=$region.region;$folder="$r\reference\cp129_polish\ao\full\$name"
 while(!(Test-Path -LiteralPath "$folder\bake.json")){Start-Sleep -Seconds 30}
 & $py "$r\tools\ao129\audit128.py" --region $name
 if($LASTEXITCODE -ne 0){throw "Raw coverage audit failed: $name"}
 $review=Get-Content -Raw "$folder\ao-coverage-review.json"|ConvertFrom-Json
 if($review.status -ne 'passed_linear_AO_and_actual_base_coverage_requires_visual_mip_review' -or $review.receiver_pixel_centres_unbaked -ne 0){
  & 'B:\SteamLibrary\steamapps\common\Blender\blender.exe' -b --python "$r\tools\ao129\local_coverage_repair.py" -- --region $name
  if($LASTEXITCODE -ne 0){throw "Local coverage repair failed: $name"}
  & $py "$r\tools\ao129\audit128.py" --region $name --corrected
  if($LASTEXITCODE -ne 0){throw "Corrected coverage audit failed: $name"}
  $review=Get-Content -Raw "$folder\ao-coverage-review-corrected.json"|ConvertFrom-Json
 }
 if($review.status -ne 'passed_linear_AO_and_actual_base_coverage_requires_visual_mip_review' -or $review.receiver_pixel_centres_unbaked -ne 0){throw "Coverage still incomplete: $name"}
 Write-Output "COVERAGE ACCEPTED $name"
}
Write-Output 'ALL TWELVE AO REGIONS AUDITED'
