param([string]$OutputDirectory = 'build098')
$ErrorActionPreference='Stop'
$paintOutput=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot $OutputDirectory))
if (-not $paintOutput.StartsWith($PSScriptRoot+'\',[StringComparison]::OrdinalIgnoreCase)) {throw 'Output must stay under runtime.'}
New-Item -ItemType Directory -Force -Path $paintOutput | Out-Null
$paintManaged='B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed'
$paintSdk=(& 'C:\Program Files\dotnet\dotnet.exe' --version).Trim()
$paintCompiler=Join-Path 'C:\Program Files\dotnet\sdk' ($paintSdk+'\Roslyn\bincore\csc.dll')
$paintArgs=@('/nologo','/nostdlib+','/target:library','/optimize+','/deterministic+',('/out:"'+(Join-Path $paintOutput 'Wardale5ATPaints.dll')+'"'))
foreach($paintRef in @('mscorlib.dll','System.dll','System.Core.dll','UnityModManager\UnityModManager.dll',
    'UnityEngine.dll','UnityEngine.CoreModule.dll','UnityEngine.AudioModule.dll','Assembly-CSharp.dll',
    'DV.LayeredAudio.dll','DV.NAudio.dll','DV.Simulation.dll','DV.ThingTypes.dll','Newtonsoft.Json.dll','netstandard.dll')) {
    $paintArgs+=('/reference:"'+(Join-Path $paintManaged $paintRef)+'"')
}
$paintCcl='B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader'
foreach($paintRef in @('CCL.Importer.dll','CCL.Types.dll')) {
    $paintArgs+=('/reference:"'+(Join-Path $paintCcl $paintRef)+'"')
}
$paintArgs+=('"'+(Join-Path $PSScriptRoot 'Wardale5ATPaints.cs')+'"')
$paintArgs+=('"'+(Join-Path $PSScriptRoot 'Wardale5ATBurner.cs')+'"')
$paintArgs+=('"'+(Join-Path $PSScriptRoot 'Wardale5ATAudio.cs')+'"')
[IO.File]::WriteAllLines((Join-Path $paintOutput 'build.rsp'),$paintArgs,[Text.UTF8Encoding]::new($false))
[IO.File]::WriteAllText((Join-Path $paintOutput 'build.log'),'',[Text.UTF8Encoding]::new($false))
& 'C:\Program Files\dotnet\dotnet.exe' $paintCompiler /noconfig ('@'+(Join-Path $paintOutput 'build.rsp')) 2>&1 | Tee-Object -FilePath (Join-Path $paintOutput 'build.log')
if($LASTEXITCODE -ne 0){throw '5AT runtime compilation failed.'}
Add-Content -LiteralPath (Join-Path $paintOutput 'build.log') -Value 'Compilation succeeded.'
Get-FileHash -LiteralPath (Join-Path $paintOutput 'Wardale5ATPaints.dll') -Algorithm SHA256
