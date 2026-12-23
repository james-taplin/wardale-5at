$ErrorActionPreference = 'Stop'
$protoRoot = Split-Path $PSScriptRoot -Parent
$liveryBuild = Join-Path $protoRoot 'build_out\5AT_Exterior_Liveries_4K'
$liverySource = Join-Path $liveryBuild '5AT_Exterior_Liveries_4K'
$liveryDestination = 'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\5AT_Exterior_Liveries_4K'
# New, separately discovered content: no loaded bundle, mod or save is replaced.
if (Test-Path -LiteralPath $liveryDestination) { throw 'Livery destination already exists; inspect it before updating.' }
$liveryValidation = Get-Content -Raw -LiteralPath (Join-Path $protoRoot 'renders\exterior_liveries_v1\package_validation.json') | ConvertFrom-Json
if ($liveryValidation.failures -ne 0 -or $liveryValidation.count -ne 45) { throw 'Package validation incomplete.' }
$liveryNative = Get-Content -Raw -LiteralPath (Join-Path $protoRoot 'build_out\cp32_exterior_liveries\checks.txt')
if ($liveryNative -notmatch 'Checks: 469; exit code: 0' -or $liveryNative -match '(?m)^FAIL ') { throw 'Native texture checks incomplete.' }
$liveryFiles = Get-Content -Raw -LiteralPath (Join-Path $liverySource 'file_sha256.json') | ConvertFrom-Json
foreach ($file in $liveryFiles.PSObject.Properties) {
    if ((Get-FileHash -LiteralPath (Join-Path $liverySource $file.Name) -Algorithm SHA256).Hash -ne $file.Value) { throw ('Source hash mismatch: ' + $file.Name) }
}
Copy-Item -LiteralPath $liverySource -Destination $liveryDestination -Recurse
foreach ($file in $liveryFiles.PSObject.Properties) {
    if ((Get-FileHash -LiteralPath (Join-Path $liveryDestination $file.Name) -Algorithm SHA256).Hash -ne $file.Value) { throw ('Installed hash mismatch: ' + $file.Name) }
}
$liveryReceipt = @{
    installedUtc = [DateTime]::UtcNow.ToString('o')
    destination = $liveryDestination
    files = $liveryFiles
    sourceManifestSha256 = (Get-FileHash -LiteralPath (Join-Path $liverySource 'file_sha256.json') -Algorithm SHA256).Hash
    modelBundleReplaced = $false
    gameRestartRequired = $true
    inGameAcceptance = 'Pending'
}
$liveryReceipt | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $liveryBuild 'installation_receipt.json')
Write-Output 'Installed both matching engine/tender liveries; all hashes verified. Restart required. Model bundle unchanged.'
