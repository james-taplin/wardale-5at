# Install the reviewed package only; never changes the car pack or saves.
$ErrorActionPreference='Stop'
$brakeRoot=$PSScriptRoot
$brakeSource=Join-Path $brakeRoot 'package\Wardale_Brakes'
$brakeTarget='B:\SteamLibrary\steamapps\common\Derail Valley\Mods\Wardale_Brakes'
$brakeBench=Join-Path (Split-Path (Split-Path $brakeRoot -Parent) -Parent) 'build_out\cp44_brake_force\checks.txt'
if(Get-Process -Name DerailValley -ErrorAction SilentlyContinue){throw 'Close Derail Valley before installing.'}
if(Test-Path -LiteralPath $brakeTarget){throw 'Brake destination already exists; inspect and back it up before replacing.'}
$brakeText=Get-Content -Raw -LiteralPath $brakeBench
if($brakeText -notmatch 'Checks: 27; exit code: 0' -or $brakeText -match '(?m)^FAIL '){throw 'Native brake bench has not passed.'}
$brakeInfo=Get-Content -Raw -LiteralPath (Join-Path $brakeSource 'Info.json')|ConvertFrom-Json
if($brakeInfo.Id-ne 'Wardale_Brakes'-or $brakeInfo.Version-ne '0.1.1'){throw 'Unexpected companion identity.'}
$brakeNames=@('Wardale_Brakes.dll','Info.json','README.md')
if(Compare-Object ((Get-ChildItem -LiteralPath $brakeSource -Name)|Sort-Object) ($brakeNames|Sort-Object)){throw 'Unexpected companion inventory.'}
$brakeHashes=@{};foreach($name in $brakeNames){$brakeHashes[$name]=(Get-FileHash -LiteralPath (Join-Path $brakeSource $name) -Algorithm SHA256).Hash}
Copy-Item -LiteralPath $brakeSource -Destination $brakeTarget -Recurse
foreach($name in $brakeNames){if((Get-FileHash -LiteralPath (Join-Path $brakeTarget $name) -Algorithm SHA256).Hash-ne $brakeHashes[$name]){throw 'Installed brake hash mismatch.'}}
$brakeReceipt=[ordered]@{installedUtc=[DateTime]::UtcNow.ToString('o');version='0.1.1';source=$brakeSource;destination=$brakeTarget;installedHashes=$brakeHashes;filesVerified=3;nativeBenchChecks=27;gameWasClosed=$true;heatChanged=$false;truckMotionChanged=$false;savesModified=$false;inGameAcceptance='Load and stopping-distance drive pending'}
$brakeReceipt|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $brakeRoot 'installation_receipt.json') -Encoding utf8
Write-Output 'Wardale Brakes 0.1.1 installed: three hashes verified. Native heat and suspension untouched.'
