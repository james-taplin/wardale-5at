$ErrorActionPreference='Stop'
$r='B:\GitHub repo\ccl_5AT';$p="$r\reference\cp129_polish\ao_clearance_v2\full";$py='C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$names=(Get-Content -Raw "$p\regions.json"|ConvertFrom-Json).regions.region
if($names.Count -ne 12){throw 'Expected twelve regions'}
do {
 $ready=0
 foreach($name in $names){
  $file="$p\$name\ao-coverage-review-corrected.json";if(!(Test-Path -LiteralPath $file)){$file="$p\$name\ao-coverage-review.json"}
  if(Test-Path -LiteralPath $file){try{$j=Get-Content -Raw $file|ConvertFrom-Json;if($j.status -eq 'passed_linear_AO_and_actual_base_coverage_requires_visual_mip_review' -and $j.receiver_pixel_centres_unbaked -eq 0 -and $j.base_flagged_area_m2 -eq 0){$ready++}}catch{}}
 }
 if($ready -lt 12){Start-Sleep -Seconds 30}
}while($ready -lt 12)
Write-Output 'All twelve corrected-candidate coverage gates passed. Staging Strong 1.0.'
& $py "$r\tools\ao129_clearance\stage.py" --out polish129_ao_final --strength 1
if($LASTEXITCODE -ne 0){throw 'Final AO stage failed'}
& "$r\tools\polish129\Validate-Final.ps1"
