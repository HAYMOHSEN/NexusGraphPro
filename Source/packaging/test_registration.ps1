param([Parameter(Mandatory)][string]$Layout)
$ErrorActionPreference = "Stop"
$root = (Resolve-Path -LiteralPath $Layout).Path
[xml]$manifest = Get-Content -Raw -LiteralPath (Join-Path $root "AppxManifest.xml")
$name = $manifest.Package.Identity.Name
if ($name -ne "Jotech.NexusGraphPro") { throw "Unexpected product identity" }
if (Get-AppxPackage -Name $name) { throw "Existing installation. Use an isolated Windows account or VM." }
if (Test-Path -LiteralPath (Join-Path $env:LOCALAPPDATA "NexusGraphPro")) { throw "Existing app data. Use an isolated account or VM." }
if (Get-ChildItem -Path (Join-Path $env:LOCALAPPDATA "Packages") -Directory -Filter "Jotech.NexusGraphPro_*") { throw "Existing package data. Use an isolated account or VM." }
Add-AppxPackage -Register (Join-Path $root "AppxManifest.xml")
$package = Get-AppxPackage -Name $name
try {
    if ($package.InstallLocation -ne $root) { throw "Unexpected registration location" }
    Write-Output "Registered $($package.PackageFullName)"
    $appId = $package.PackageFamilyName + "!NexusGraphPro"
    Start-Process explorer.exe -ArgumentList "shell:AppsFolder\$appId" -WindowStyle Hidden
    $exe = Join-Path $root "NexusGraphPro\NexusGraphPro.exe"
    $end = (Get-Date).AddSeconds(45)
    do {
        Start-Sleep -Milliseconds 400
        $window = Get-Process -Name NexusGraphPro -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $exe -and $_.MainWindowTitle -eq "NexusGraph Pro" }
    } until ($window -or (Get-Date) -ge $end)
    if (-not $window) { throw "Start-menu activation did not produce the app window" }
    Write-Output "PASS Start-menu activation with package identity under the current standard-user token."
} finally {
    if ($package -and $package.InstallLocation -eq $root) { Remove-AppxPackage -Package $package.PackageFullName }
}
if (Get-AppxPackage -Name $name) { throw "Package registration still present" }
Write-Output "PASS test registration removed"
