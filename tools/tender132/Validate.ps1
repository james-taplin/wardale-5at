$ErrorActionPreference='Stop'
$r='B:\GitHub repo\ccl_5AT';$project=Join-Path $r 'PROTO 5AT';$proof=Join-Path $r 'reference\cp132_tender'
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'"|Where-Object {$_.CommandLine -like ('*'+$project+'*')}){throw 'Unity project open'}
$env:PROTO_AO_RECEIPT="$r\build_out\tender132_candidate\candidate-receipt.json";$env:PROTO_AO_REVIEW128='1';$env:PROTO_AO_FULL='1';$env:PROTO_AO_STUDIO='1';$env:PROTO_AO_EXPECT_STRENGTH='1';$env:PROTO_AO_PAINT='DVRT_New';$env:PROTO_TENDER132='1';$env:PROTO_TENDER132_INSPECT='1'
function Run($method,$name){
 $out=Join-Path $proof $name;if(Test-Path -LiteralPath $out){throw "Evidence already exists $name"}
 $env:PROTO_AO_REVIEW_DIR=$out;$env:PROTO_POLISH_CHECKS=$out
 $p=Start-Process 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -WindowStyle Hidden -ArgumentList ('-projectPath "'+$project+'" -executeMethod Proto5ATBuild.'+$method+' -logFile "'+$out+'.log"') -PassThru
 Write-Output "START $name PID $($p.Id)";while(-not $p.WaitForExit(10000)){Write-Output "RUNNING $name"};if($p.ExitCode -ne 0){throw "Native check failed $name"}
 if($method -eq 'CheckSerialization129'){$j=Get-Content -Raw "$out\serialization-checks.json"|ConvertFrom-Json;if($j.status -ne 'passed_exact_CCL_custom_serialization_with_negative_control'){throw 'Serialization failed'}}
 else{$j=Get-Content -Raw "$out\native-pilot.json"|ConvertFrom-Json;if($j.exception){throw $j.exception}}
 Write-Output "PASS $name"
}
Run 'CheckSerialization129' 'serialization-native-final'
$env:PROTO_AO_REVIEW_VIEWS='tender132_quarter,tender132_bearing'
$env:PROTO_TENDER132_YAW='10';$env:PROTO_TENDER132_LOD='0';Run 'ReviewAO100Pilot' 'yaw_positive_LOD0'
$env:PROTO_TENDER132_YAW='-10';$env:PROTO_TENDER132_LOD='1';Run 'ReviewAO100Pilot' 'yaw_negative_LOD1'
$env:PROTO_TENDER132_YAW='0';$env:PROTO_TENDER132_LOD='2';Run 'ReviewAO100Pilot' 'straight_LOD2'
