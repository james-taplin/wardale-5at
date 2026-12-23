param([string]$OutputName = 'cp31_model_polish_final')
$ErrorActionPreference = 'Stop'
$protoRoot = Split-Path $PSScriptRoot -Parent
$protoProject = Join-Path $protoRoot 'PROTO 5AT'
$protoOutputRoot = [IO.Path]::GetFullPath((Join-Path $protoRoot 'build_out'))
$protoOutput = [IO.Path]::GetFullPath((Join-Path $protoOutputRoot $OutputName))
if (-not $protoOutput.StartsWith($protoOutputRoot + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Output must be a child of build_out.' }
$protoEditors = Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($protoProject) }
if ($protoEditors) { throw 'Close the PROTO 5AT editor before running native checks.' }
New-Item -ItemType Directory -Path $protoOutput -Force | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $protoProject 'Assets\5AT\Editor')
$env:PROTO_CHECK_OUT = $protoOutput
$protoLog = Join-Path $protoOutput ('unity-check-' + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss') + '.log')
$protoArgs = '-projectPath "' + $protoProject + '" -executeMethod Proto5ATBuild.InspectModelPolish -logFile "' + $protoLog + '"'
$protoProcess = Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $protoArgs -WindowStyle Hidden -PassThru
$protoProcess.WaitForExit()
if ($protoProcess.ExitCode -ne 0 -or (Select-String -LiteralPath $protoLog -Pattern 'error CS\d+' -Quiet)) { throw "Native checks failed; inspect $protoLog" }
if (Select-String -LiteralPath $protoLog -Pattern "Unexpected state:|Can't find Indicator|Write attempted, but not allowed" -Quiet) { throw "Native connection/indicator error; inspect $protoLog" }
$protoReport = Get-Content -Raw -LiteralPath (Join-Path $protoOutput 'inspection.txt')
if ($protoReport -notmatch 'exit code: 0' -or $protoReport -match '(?m)^FAIL ') { throw 'Native checks did not pass.' }
Write-Output ($protoReport -split '\r?\n' | Where-Object { $_ -like 'Final model polish checks:*' })

