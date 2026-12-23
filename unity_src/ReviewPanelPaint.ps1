param([string]$OutputName='cp52_panel_paint_final',[switch]$Baseline)
$ErrorActionPreference='Stop';$wardaleRoot=Split-Path $PSScriptRoot -Parent;$wardaleProject=Join-Path $wardaleRoot 'PROTO 5AT'
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'"|Where-Object{$_.CommandLine -and $_.CommandLine.Contains($wardaleProject)}){throw 'Close the project Editor first.'}
$wardaleOutput=[IO.Path]::GetFullPath((Join-Path (Join-Path $wardaleRoot 'renders') $OutputName))
if(-not $wardaleOutput.StartsWith($wardaleRoot+'\renders\',[StringComparison]::OrdinalIgnoreCase)){throw 'Invalid output path.'}
New-Item -ItemType Directory -Path $wardaleOutput -Force|Out-Null;Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $wardaleProject 'Assets\5AT\Editor')
$env:PROTO_CHECK_OUT=$wardaleOutput;$env:PROTO_PANEL_PAINT_BASELINE=if($Baseline){'1'}else{'0'}
$env:PROTO_REVIEW_BUNDLE=Join-Path $wardaleRoot $(if($Baseline){'reference\cp52_before_panel_paint\installed029\ccl_bundle'}else{'build_out\release0210_model_panel_paint_final\Wardale 5AT\ccl_bundle'})
$wardaleLog=Join-Path $wardaleOutput 'unity-review.log'
$wardaleProcess=Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList ('-projectPath "'+$wardaleProject+'" -executeMethod Proto5ATBuild.ReviewPanelPaint -logFile "'+$wardaleLog+'"') -WindowStyle Hidden -PassThru
while(-not $wardaleProcess.WaitForExit(1000)){if((Test-Path -LiteralPath $wardaleLog) -and (Select-String -LiteralPath $wardaleLog -Pattern 'error CS\d+|executeMethod method .* could not be found' -Quiet)){Stop-Process -Id $wardaleProcess.Id;throw "Panel paint review compilation failed; inspect $wardaleLog"}}
if($wardaleProcess.ExitCode-ne 0){throw "Panel paint review failed; inspect $wardaleLog"};Get-Content -LiteralPath (Join-Path $wardaleOutput 'checks.txt')
