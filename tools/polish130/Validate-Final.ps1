$ErrorActionPreference='Stop'
$r='B:\GitHub repo\ccl_5AT';$project="$r\PROTO 5AT";$stage="$r\build_out\polish130_complete";$proof="$r\reference\cp130_zfight\final"
$env:PROTO_AO_RECEIPT="$stage\candidate-receipt.json";$env:PROTO_AO_FULL='1';$env:PROTO_AO_REVIEW128='1';$env:PROTO_POLISH129='';$env:PROTO_ZFIGHT130='1';$env:PROTO_REAR130='1';$env:PROTO_AO_STUDIO='1';$env:PROTO_AO_EXPECT_STRENGTH='1';$env:PROTO_AO_PAINT='DVRT_New';$env:PROTO_AO_REVIEW_VIEWS='water_contact_0,water_contact_1,water_contact_2,floor_rear_0,floor_rear_1,floor_rear_2,floor_front_0,floor_front_1,floor_front_2,rear_lights,rear_head_close,rear_markers_close'
function Run([string]$method,[string]$name,[string]$report){
 $out="$proof\$name";if(Test-Path -LiteralPath $out){throw 'Evidence already exists'}
 if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'"|Where-Object{$_.CommandLine -and $_.CommandLine.Contains($project)}){throw '5AT Unity project already running'}
 $env:PROTO_AO_REVIEW_DIR=$out;$env:PROTO_POLISH_CHECKS=$out
 $p=Start-Process 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -WindowStyle Hidden -ArgumentList ('-projectPath "'+$project+'" -executeMethod Proto5ATBuild.'+$method+' -logFile "'+$out+'.log"') -PassThru
 Write-Output "START $name PID $($p.Id)";$p.WaitForExit();if($p.ExitCode -ne 0){throw "Unity failed: $name"}
 if($report){$j=Get-Content -Raw "$out\$report"|ConvertFrom-Json;if($j.status -eq 'failed' -or $j.status -eq 'running'){throw "Failed: $name"};Write-Output "$name : $($j.status)"}
}
Run 'ReviewAO100Pilot' 'native_comparison' 'native-pilot.json'
Run 'CheckSerialization129' 'native_serialization' 'serialization-checks.json'
Run 'CheckPolish129' 'native_controls' 'checks.json'
$env:PROTO_VIEW127_BUNDLE="$stage\Wardale 5AT\ccl_bundle";$env:PROTO_VIEW127_OUTPUT='B:\GitHub repo\ccl_5AT\reviews\5AT Interactive 3D Review\assets128_polish130'
if(Test-Path -LiteralPath $env:PROTO_VIEW127_OUTPUT){throw 'Viewer assets already exist'}
Run 'ExportViewer127' 'native_viewer_export' ''



