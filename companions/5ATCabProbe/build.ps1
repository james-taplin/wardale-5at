param([string]$DVRoot = 'B:\SteamLibrary\steamapps\common\Derail Valley')
$ErrorActionPreference = 'Stop'
$probeRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$dotnet = Join-Path $env:ProgramFiles 'dotnet\dotnet.exe'
& $dotnet build (Join-Path $probeRoot '5ATCabProbe.csproj') -c Release --nologo "/p:DVRoot=$DVRoot" /p:NuGetAudit=false
if ($LASTEXITCODE -ne 0) { throw 'Cab probe compilation failed' }
& $dotnet run --project (Join-Path $probeRoot 'SelfTest\SelfTest.csproj') -c Release -- (Join-Path $probeRoot 'selftest.json')
if ($LASTEXITCODE -ne 0) { throw 'Ring and trigger selftest failed' }
$payload = Join-Path $probeRoot 'package\5ATCabProbe'
New-Item -ItemType Directory -Path $payload -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $probeRoot 'bin\Release\net48\5ATCabProbe.dll') -Destination $payload -Force
Copy-Item -LiteralPath (Join-Path $probeRoot 'Info.json'),(Join-Path $probeRoot 'README.md') -Destination $payload -Force
$allowedNames = @('5ATCabProbe.dll','Info.json','README.md')
$unexpected = Get-ChildItem -LiteralPath $payload | Where-Object { $_.PSIsContainer -or $_.Name -notin $allowedNames }
if ($unexpected) { throw 'Unexpected content in diagnostic payload folder; refusing to bundle caches or logs' }
$archive = Join-Path $probeRoot '5AT Cab Probe 0.1.0.zip'
Compress-Archive -LiteralPath $payload -DestinationPath $archive -Force
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [IO.Compression.ZipFile]::OpenRead($archive)
try {
    $members = @($zip.Entries | ForEach-Object { $_.FullName.Replace('\','/') })
    if ($members.Count -ne 3 -or @($members | Where-Object { $_ -notmatch '^5ATCabProbe/(5ATCabProbe\.dll|Info\.json|README\.md)$' }).Count -gt 0) { throw 'Unexpected ZIP member structure' }
} finally { $zip.Dispose() }
$records = Get-ChildItem -LiteralPath $payload -File | ForEach-Object {
    [pscustomobject]@{ file=$_.Name; bytes=$_.Length; sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant() }
}
[pscustomobject]@{ status='Compiled packaged diagnostics only not installed'; payload=$payload; archive=$archive; archiveSha256=(Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant(); members=$members; files=$records } | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $probeRoot 'build-validation.json') -Encoding UTF8
Write-Output "Packaged $archive"
Write-Output 'Not installed and no game/mod files changed'
