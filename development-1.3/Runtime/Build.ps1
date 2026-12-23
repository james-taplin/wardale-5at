param(
    [Parameter(Mandatory=$true)][string]$GamePath,
    [string]$DotnetPath = 'dotnet',
    [string]$OutputDirectory = (Join-Path $PSScriptRoot 'bin')
)
$ErrorActionPreference='Stop'
$managed=Join-Path $GamePath 'DerailValley_Data\Managed'
$ccl=Join-Path $GamePath 'Mods\DVCustomCarLoader'
if(-not (Test-Path -LiteralPath $managed)){throw 'GamePath must be the Derail Valley installation folder'}
$sdk=(& $DotnetPath --version).Trim()
if($LASTEXITCODE -ne 0){throw 'A .NET SDK is required'}
$sdkLine=(& $DotnetPath --list-sdks | Where-Object {$_ -like ($sdk+' *')} | Select-Object -First 1)
if($sdkLine -notmatch '\[(.+)\]'){throw 'Cannot locate the selected .NET SDK'}
$compiler=Join-Path $Matches[1] ($sdk+'\Roslyn\bincore\csc.dll')
$output=[IO.Path]::GetFullPath($OutputDirectory)
New-Item -ItemType Directory -Path $output -Force | Out-Null
$arguments=@('/nologo','/nostdlib+','/target:library','/optimize+','/deterministic+',('/out:"'+(Join-Path $output 'Wardale5ATPaints.dll')+'"'))
foreach($reference in @('mscorlib.dll','System.dll','System.Core.dll','UnityModManager\UnityModManager.dll','UnityEngine.dll','UnityEngine.CoreModule.dll','UnityEngine.AudioModule.dll','Assembly-CSharp.dll','DV.LayeredAudio.dll','DV.NAudio.dll','DV.Simulation.dll','DV.ThingTypes.dll','Newtonsoft.Json.dll','netstandard.dll')){
 $path=Join-Path $managed $reference
 if(-not(Test-Path -LiteralPath $path)){throw ('Missing game reference '+$path)}
 $arguments+=('/reference:"'+$path+'"')
}
foreach($reference in @('CCL.Importer.dll','CCL.Types.dll')){
 $path=Join-Path $ccl $reference
 if(-not(Test-Path -LiteralPath $path)){throw ('Install CCL before compiling '+$reference)}
 $arguments+=('/reference:"'+$path+'"')
}
foreach($source in @('Wardale5ATPaints.cs','Wardale5ATBurner.cs','Wardale5ATAudio.cs')){$arguments+=('"'+(Join-Path $PSScriptRoot $source)+'"')}
$response=Join-Path $output 'build.rsp'
[IO.File]::WriteAllLines($response,$arguments,[Text.UTF8Encoding]::new($false))
& $DotnetPath $compiler /noconfig ('@'+$response)
if($LASTEXITCODE -ne 0){throw 'Runtime compilation failed'}
Write-Output ('Compiled '+(Join-Path $output 'Wardale5ATPaints.dll'))
