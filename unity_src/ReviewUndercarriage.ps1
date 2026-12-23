param([ValidateSet('Native','Geometry','Paint')][string]$Mode='Native',[string]$OutputName='cp54_undercarriage_native',[string]$Bundle='build_out\release0211_undercarriage_candidate\Wardale 5AT\ccl_bundle')
$ErrorActionPreference='Stop'
$wardaleRoot=Split-Path $PSScriptRoot -Parent
$wardaleProject=Join-Path $wardaleRoot 'PROTO 5AT'
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'"|Where-Object{$_.CommandLine -and $_.CommandLine.Contains($wardaleProject)}){throw 'The project Editor is already in use.'}
$wardaleOutput=[IO.Path]::GetFullPath((Join-Path (Join-Path $wardaleRoot 'renders') $OutputName))
if(-not $wardaleOutput.StartsWith($wardaleRoot+'\renders\',[StringComparison]::OrdinalIgnoreCase)){throw 'Invalid review output path.'}
$wardaleBundle=[IO.Path]::GetFullPath((Join-Path $wardaleRoot $Bundle))
if(-not $wardaleBundle.StartsWith($wardaleRoot+'\',[StringComparison]::OrdinalIgnoreCase) -or -not(Test-Path -LiteralPath $wardaleBundle)){throw 'Invalid review bundle.'}
New-Item -ItemType Directory -Path $wardaleOutput -Force|Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $wardaleProject 'Assets\5AT\Editor')
$env:PROTO_CHECK_OUT=$wardaleOutput
$env:PROTO_REVIEW_BUNDLE=$wardaleBundle
$env:PROTO_PANEL_PAINT_BASELINE='0'
$wardaleMethod=switch($Mode){'Native'{'CheckUndercarriageBrakePresentation'}'Geometry'{'ReviewUndercarriage'}'Paint'{'ReviewPanelPaint'}}
$wardaleLog=Join-Path $wardaleOutput 'unity-review.log'
$wardaleProcess=Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList ('-projectPath "'+$wardaleProject+'" -executeMethod Proto5ATBuild.'+$wardaleMethod+' -logFile "'+$wardaleLog+'"') -WindowStyle Hidden -PassThru
while(-not $wardaleProcess.WaitForExit(1000)){
 if((Test-Path -LiteralPath $wardaleLog) -and (Select-String -LiteralPath $wardaleLog -Pattern 'error CS\d+|executeMethod method .* could not be found' -Quiet)){
  Stop-Process -Id $wardaleProcess.Id
  throw "Review compilation failed; inspect $wardaleLog"
 }
}
if($wardaleProcess.ExitCode-ne 0){throw "Review failed; inspect $wardaleLog"}
$wardaleReport=switch($Mode){'Native'{'native_brake_presentation_checks.txt'}'Geometry'{'undercarriage_checks.txt'}'Paint'{'checks.txt'}}
Get-Content -LiteralPath (Join-Path $wardaleOutput $wardaleReport) -Tail 14
