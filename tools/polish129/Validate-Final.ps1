$ErrorActionPreference='Stop'
$r='B:\GitHub repo\ccl_5AT';$project="$r\PROTO 5AT";$proof="$r\reference\cp129_polish";$stage="$r\build_out\polish129_ao_final"
$receipt=Get-Content -Raw "$stage\candidate-receipt.json"|ConvertFrom-Json
$review=$receipt|Select-Object *;$review.baseline="$r\build_out\artwork128_ao_full_review\Wardale 5AT\ccl_bundle"
$review.baseline_sha256='66a8d3c314f2c070111dbebea172b238aa4a4186b632bc4bb38ba2b5a24cb835'
$env:PROTO_POLISH_HEADLESS=''
$review|ConvertTo-Json -Depth 100|Set-Content -Encoding UTF8 "$stage\native-review-receipt.json"
$env:PROTO_AO_RECEIPT="$stage\native-review-receipt.json";$env:PROTO_AO_FULL='1';$env:PROTO_AO_REVIEW128='1';$env:PROTO_POLISH129='1';$env:PROTO_AO_STUDIO='1';$env:PROTO_AO_EXPECT_STRENGTH='1';$env:PROTO_AO_GPU_POINTS="$stage\gpu-sample-points.json"
function Run-Review([string]$method,[string]$name,[string]$report){
 $out="$proof\$name"
 if(Test-Path -LiteralPath $out){throw "Refuse existing evidence $out"}
 if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'"|Where-Object{$_.CommandLine -and $_.CommandLine.Contains($project)}){throw 'Project already open'}
 $env:PROTO_AO_REVIEW_DIR=$out;$env:PROTO_POLISH_CHECKS=$out;$env:PROTO_AO_CONTRACT_DIR=$out;$env:PROTO_REPAIR124_CHECKS=$out;$env:PROTO_ARTWORK106_SKIN_REVIEW=$out
 $arguments='-projectPath "'+$project+'" -executeMethod Proto5ATBuild.'+$method+' -logFile "'+$out+'.log"'
 $process=Start-Process 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $arguments -WindowStyle Hidden -PassThru
 Write-Output "START $name PID $($process.Id)"
 $process.WaitForExit()
 if($process.ExitCode -ne 0){throw "Unity failed $name exit $($process.ExitCode)"}
 if($report){$j=Get-Content -Raw "$out\$report"|ConvertFrom-Json;if($j.status -eq 'failed'){throw "Failed report $name"};Write-Output "ACCEPTED $name $($j.status)"}
}
$env:PROTO_AO_PAINT='DVRT_New';$env:PROTO_AO_REVIEW_VIEWS=''
Run-Review 'CheckSerialization129' 'native_final_serialization' 'serialization-checks.json'
Run-Review 'ReviewAO100Pilot' 'native_final_DVRT_New' 'native-pilot.json'
$env:PROTO_AO_PAINT='DVRT'
Run-Review 'ReviewAO100Pilot' 'native_final_DVRT' 'native-pilot.json'
$env:PROTO_POLISH129_CLAY='1';$env:PROTO_AO_REVIEW_VIEWS='body,front_sweep,rod_frame,cab_inside,cab_rear,polish_gauges,polish_drain_right,polish_drain_left,polish_cabinet,polish_tender_spring,polish_spring_detail,polish_louver,polish_swoosh'
Run-Review 'ReviewAO100Pilot' 'native_final_clay' 'native-pilot.json'
$env:PROTO_POLISH129_CLAY='';$env:PROTO_AO_REVIEW_VIEWS='';$env:PROTO_AO_PAINT='DVRT_New'
Run-Review 'CheckPolish129' 'native_final_controls' 'checks.json'
Run-Review 'CheckAO100Contracts' 'native_final_contracts' 'native-contracts.json'
$env:PROTO_REPAIR124_BUNDLE=$receipt.candidate
Run-Review 'CheckRepair124' 'native_final_repair' 'repair-contracts.json'
$env:PROTO_ARTWORK106_BUNDLE=$receipt.candidate;$env:PROTO_ARTWORK106_SKIN_PACK="$r\build_out\artwork128_palette_lining\5AT_Artwork_Concept_Liveries_4K";$env:PROTO_ARTWORK106_STRIPE_REVIEW='1';$env:PROTO_ARTWORK106_BUILTIN=''
Run-Review 'ReviewArtwork106Skins' 'native_final_optional' 'native-skin-review.json'
$env:PROTO_VIEW127_BUNDLE=$receipt.candidate;$env:PROTO_VIEW127_OUTPUT='B:\GitHub repo\ccl_5AT\reviews\5AT Interactive 3D Review\assets128_polish129'
if(Test-Path -LiteralPath $env:PROTO_VIEW127_OUTPUT){throw 'Viewer assets already exist'}
Run-Review 'ExportViewer127' 'native_final_viewer_export' ''
Write-Output 'NATIVE SUITE COMPLETE; PIXEL REVIEW AND VIEWER PREPARATION REMAIN'



