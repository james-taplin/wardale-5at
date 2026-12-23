$ErrorActionPreference = 'Stop'
$protoRoot = Split-Path $PSScriptRoot -Parent
$protoProject = Join-Path $protoRoot 'PROTO 5AT'
$protoEditors = Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($protoProject) }
if ($protoEditors) { throw 'Close the PROTO 5AT editor before running native checks.' }
Copy-Item -Path (Join-Path $PSScriptRoot 'Editor\*.cs') -Destination (Join-Path $protoProject 'Assets\5AT\Editor')
foreach ($protoMethod in @('CheckNativePower', 'CheckPhysics')) {
    $protoLog = Join-Path $protoRoot ('build_out\unity-' + $protoMethod + '-' + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss') + '.log')
    $protoArgs = '-projectPath "' + $protoProject + '" -executeMethod Proto5ATBuild.' + $protoMethod + ' -logFile "' + $protoLog + '"'
    $protoProcess = Start-Process -FilePath 'B:\Games\Unity 2019.4.40f1\Editor\Unity.exe' -ArgumentList $protoArgs -WindowStyle Hidden -PassThru
    $protoProcess.WaitForExit()
    if ($protoProcess.ExitCode -ne 0 -or (Select-String -LiteralPath $protoLog -Pattern 'error CS\d+' -Quiet)) { throw "$protoMethod failed; inspect $protoLog" }
    $protoResult = if ($protoMethod -eq 'CheckNativePower') { 'native-power-checks.txt' } else { 'native-physics-checks.txt' }
    $protoReport = Get-Content -Raw -LiteralPath (Join-Path $protoRoot ('build_out\' + $protoResult))
    if ($protoReport -notmatch 'exit code: 0' -or $protoReport -match '(?m)^FAIL ') { throw "$protoMethod did not pass; inspect $protoResult" }
    Write-Output ($protoReport -split '\r?\n' | Where-Object { $_ -like 'Checks:*' })
}
