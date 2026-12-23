param(
    [Parameter(Mandatory=$true)][string]$UnityPath,
    [Parameter(Mandatory=$true)][string]$GamePath,
    [string]$OutputDirectory = (Join-Path $PSScriptRoot ('Build\'+[DateTime]::Now.ToString('yyyyMMdd-HHmmss'))),
    [string]$DotnetPath = 'dotnet'
)
$ErrorActionPreference='Stop'
$project=Join-Path $PSScriptRoot 'UnityProject'
if(-not(Test-Path -LiteralPath $UnityPath -PathType Leaf)){throw 'Supply the Unity 2019.4.40f1 executable'}
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object {$_.CommandLine -and $_.CommandLine.Contains($project)}){throw 'Close this source-copy Editor before a command-line build'}
$output=[IO.Path]::GetFullPath($OutputDirectory)
if(Test-Path -LiteralPath $output){throw 'Choose a new output folder so an existing build is not overwritten'}
& (Join-Path $PSScriptRoot 'Runtime\Build.ps1') -GamePath $GamePath -DotnetPath $DotnetPath
New-Item -ItemType Directory -Path $output | Out-Null
$env:WARDALE_OUT=$output
$log=Join-Path $output 'unity-build.log'
$args='-projectPath "'+$project+'" -executeMethod WardaleSourceTools.BuildFromCommandLine -logFile "'+$log+'"'
$process=Start-Process -FilePath $UnityPath -ArgumentList $args -WindowStyle Hidden -PassThru
$process.WaitForExit()
if($process.ExitCode -ne 0 -or (Select-String -LiteralPath $log -Pattern 'error CS\d+|scripts have compile errors' -Quiet)){throw ('Build failed see '+$log)}
if(-not(Test-Path -LiteralPath (Join-Path $output 'Wardale 5AT\ccl_bundle'))){throw 'Expected bundle missing'}
Write-Output ('Built '+(Join-Path $output 'Wardale 5AT')+' no game installation performed')
