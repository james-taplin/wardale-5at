param([string]$ReviewName = 'cab_materials_v2')
# Render instantiated copies of the most recently built cab, without deployment.
$ErrorActionPreference = 'Stop'
$cabRoot = Split-Path $PSScriptRoot -Parent
$cabProject = Join-Path $cabRoot 'PROTO 5AT'
$cabReviewRoot = Join-Path $cabRoot ('renders\' + $ReviewName + '\unity_previews')
$cabReviewWriters = Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($cabProject) }
if ($cabReviewWriters) { throw 'Close the PROTO 5AT Unity Editor before reviewing.' }
New-Item -ItemType Directory -Path $cabReviewRoot -Force | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $cabProject 'Assets\5AT\Editor')
$env:PROTO_CAB_REVIEW = $cabReviewRoot
$cabReviewArgs = '-projectPath "' + $cabProject + '" -executeMethod Proto5ATBuild.ReviewCabMaterials -logFile "' + (Join-Path $cabReviewRoot 'unity-review.log') + '"'
$cabReviewProcess = Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $cabReviewArgs -WindowStyle Hidden -PassThru
$cabReviewProcess.WaitForExit()
if ($cabReviewProcess.ExitCode -ne 0) { throw 'Cab material review failed; inspect unity-review.log.' }
$cabReviewReport = Get-Content -LiteralPath (Join-Path $cabReviewRoot 'material_review_checks.txt') -Raw
if ($cabReviewReport -match '(?m)^FAIL ' -or $cabReviewReport -notmatch 'Checks:') { throw 'Cab material review checks did not pass.' }
Write-Output $cabReviewReport
