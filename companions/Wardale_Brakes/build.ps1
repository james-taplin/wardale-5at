param(
    [string]$DVRoot = "B:\SteamLibrary\steamapps\common\Derail Valley",
    # Copies into <DV>\Mods\Wardale_Brakes. Only with the game closed.
    [switch]$Install
)
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$managed = Join-Path $DVRoot "DerailValley_Data\Managed"
$umm = Join-Path $managed "UnityModManager\UnityModManager.dll"
$harmony = Join-Path $managed "UnityModManager\0Harmony.dll"
foreach ($p in $umm, $harmony) { if (-not (Test-Path -LiteralPath $p)) { throw "Missing: $p" } }
$dotnet = Join-Path $env:ProgramFiles "dotnet\dotnet.exe"
& $dotnet build (Join-Path $here "Wardale_Brakes\Wardale_Brakes.csproj") -c Release --nologo "/p:DVRoot=$DVRoot" "/p:UMMDll=$umm" "/p:HarmonyDll=$harmony"
if ($LASTEXITCODE -ne 0) { throw "build failed" }
$pkgRoot = Join-Path $here "package"
$pkg = Join-Path $pkgRoot "Wardale_Brakes"
New-Item $pkg -ItemType Directory -Force | Out-Null
Copy-Item (Join-Path $here "Wardale_Brakes\bin\Release\net48\Wardale_Brakes.dll") $pkg
Copy-Item (Join-Path $here "Info.json") $pkg
Copy-Item (Join-Path $here "README.md") $pkg
Write-Host "Packaged: $pkg"
if ($Install) {
    if (Get-Process DerailValley -ErrorAction SilentlyContinue) { throw "Close Derail Valley before installing." }
    $target = Join-Path $DVRoot "Mods\Wardale_Brakes"
    New-Item $target -ItemType Directory -Force | Out-Null
    Copy-Item (Join-Path $pkg "*") $target -Force
    Write-Host "Installed to $target"
} else { Write-Host "Not installed (pass -Install with the game closed)." }
