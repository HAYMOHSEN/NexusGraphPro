<#
.SYNOPSIS
  Builds NexusGraph Pro for Windows: tests, PyInstaller build, portable ZIP, and the Microsoft Store MSIX.

.DESCRIPTION
  Run from PowerShell on a Windows 10/11 x64 PC that has Python 3.11-3.13 (python.org) and the Windows 10/11 SDK
  (for makeappx.exe / makepri.exe). No administrator rights are needed.

    powershell -ExecutionPolicy Bypass -File .\packaging\build_store.ps1 -IdentityName "<Package/Identity/Name from Partner Center>"

  Outputs (relative to the FinalApplication folder):
    Release\NexusGraphPro\NexusGraphPro.exe              portable build (run it directly to test)
    Release\NexusGraphPro-<ver>-portable-x64.zip
    Package\NexusGraphPro_<ver>_x64.msix                 upload this to Partner Center (unsigned; the Store signs it)
    Package\PACKAGE_VERIFICATION.txt                     what was built, hashes and checks

  Without -IdentityName a LOCAL TEST package is produced (file name ends in _LOCALTEST). Never upload that one.
#>
[CmdletBinding()]
param(
    [string]$IdentityName = "",
    [string]$Publisher = "CN=73B709AB-BF94-4318-AE43-BAAA136F59D9",
    [string]$PublisherDisplayName = "Jotech",
    [string]$DisplayName = "NexusGraph Pro",
    [string]$Version = "2.0.0.0",
    [string]$PythonVersion = "3.12",
    [switch]$SkipTests,
    [switch]$SkipBuild,
    [switch]$SideloadCert,
    [switch]$Installer,
    [switch]$RunWack
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version 2.0

$Source = Split-Path -Parent $PSScriptRoot
$Final = Split-Path -Parent $Source
$BuildDir = Join-Path $Final "Build"
$ReleaseDir = Join-Path $Final "Release"
$PackageDir = Join-Path $Final "Package"
$AssetsSrc = Join-Path $Final "StoreAssets\ManifestAssets"
$Venv = Join-Path $BuildDir "venv"
$Py = Join-Path $Venv "Scripts\python.exe"
$Report = New-Object System.Collections.Generic.List[string]

function Step($text) { Write-Host ""; Write-Host "==> $text" -ForegroundColor Cyan; $Report.Add("[step] $text") }
function Note($text) { Write-Host "    $text"; $Report.Add("       $text") }
function Fail($text) { Write-Host "ERROR: $text" -ForegroundColor Red; exit 1 }

function Invoke-Checked {
    param([string]$Exe, [string[]]$Arguments, [string]$What)
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { Fail "$What failed (exit code $LASTEXITCODE)." }
}

function Clear-GeneratedDirectory([string]$Path, [string]$Root) {
    if (-not (Test-Path -LiteralPath $Path)) { return }
    $item = Get-Item -LiteralPath $Path -Force
    $parent = (Resolve-Path -LiteralPath $Root).Path
    if ($item.Parent.FullName -ne $parent -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Unexpected build output path: $Path"
    }
    Remove-Item -LiteralPath $item.FullName -Recurse -Force
}
function Find-SdkTool([string]$Name) {
    $roots = @()
    if (${env:ProgramFiles(x86)}) { $roots += (Join-Path ${env:ProgramFiles(x86)} "Windows Kits\10\bin") }
    if ($env:ProgramFiles) { $roots += (Join-Path $env:ProgramFiles "Windows Kits\10\bin") }
    foreach ($root in $roots) {
        if (-not (Test-Path $root)) { continue }
        $found = Get-ChildItem -Path $root -Filter $Name -Recurse -ErrorAction SilentlyContinue |
            Where-Object { $_.FullName -match "\\x64\\" } |
            Sort-Object -Property @{ Expression = { try { [version]$_.Directory.Parent.Name } catch { [version]"0.0" } } } -Descending |
            Select-Object -First 1
        if ($found) { return $found.FullName }
    }
    return $null
}

# ------------------------------------------------------------------ checks
Step "Checking inputs"
if ($Version -notmatch '^\d+\.\d+\.\d+\.0$') { Fail "Version must look like 2.0.0.0 (the Store reserves the last number; keep it 0)." }
$LocalTest = $false
if ([string]::IsNullOrWhiteSpace($IdentityName)) {
    $IdentityName = "Jotech.NexusGraphPro.LocalTest"
    $LocalTest = $true
    Write-Host "    No -IdentityName given: building a LOCAL TEST package. Do NOT upload it to Partner Center." -ForegroundColor Yellow
}
if ($IdentityName -notmatch '^[A-Za-z0-9.\-]{3,50}$') { Fail "IdentityName '$IdentityName' is not a valid package name." }
if ($Publisher -notmatch '^CN=') { Fail "Publisher must start with CN= (copy it from Partner Center > Product identity)." }
if (-not (Test-Path (Join-Path $AssetsSrc "Square44x44Logo.png"))) { Fail "Manifest assets not found in $AssetsSrc." }
Note "Identity: $IdentityName | Publisher: $Publisher | Version: $Version | Display name: $DisplayName"

foreach ($d in @($BuildDir, $ReleaseDir, $PackageDir)) { New-Item -ItemType Directory -Force -Path $d | Out-Null }

# ------------------------------------------------------------------ python environment
if (-not $SkipBuild) {
    Step "Preparing the Python build environment"
    if (-not (Test-Path $Py)) {
        $launcher = Get-Command py -ErrorAction SilentlyContinue
        if ($launcher) { Invoke-Checked "py" @("-$PythonVersion", "-m", "venv", $Venv) "Creating the virtual environment" }
        else { Invoke-Checked "python" @("-m", "venv", $Venv) "Creating the virtual environment" }
    }
    $env:PYTHONUTF8 = "1"
    Invoke-Checked $Py @("-m", "pip", "install", "-r", (Join-Path $Source "requirements-windows-x64.lock")) "Installing dependencies"
    $pyver = & $Py -c "import sys; print(sys.version.split()[0])"
    Note "Python $pyver"

    if (-not $SkipTests) {
        Step "Running the test suite"
        $env:QT_QPA_PLATFORM = "offscreen"
        Push-Location $Source
        try { Invoke-Checked $Py @("-m", "pytest", "-q", "tests") "Tests" } finally { Pop-Location; Remove-Item Env:\QT_QPA_PLATFORM -ErrorAction SilentlyContinue }
        Note "All tests passed"
    }

    Step "Building the Windows executable (PyInstaller)"
    Push-Location $Source
    try {
        Invoke-Checked $Py @("-m", "PyInstaller", "--clean", "--noconfirm", "--distpath", (Join-Path $BuildDir "dist"),
            "--workpath", (Join-Path $BuildDir "work"), (Join-Path $Source "packaging\NexusGraphPro.spec")) "PyInstaller"
    } finally { Pop-Location }
}

$Dist = Join-Path $BuildDir "dist\NexusGraphPro"
$Exe = Join-Path $Dist "NexusGraphPro.exe"
if (-not (Test-Path $Exe)) { Fail "Build output not found: $Exe" }
Note ("Executable: {0:N1} MB, folder: {1:N0} MB" -f ((Get-Item $Exe).Length / 1MB),
      ((Get-ChildItem $Dist -Recurse -File | Measure-Object Length -Sum).Sum / 1MB))

# ------------------------------------------------------------------ portable release
Step "Creating the portable release"
$RelApp = Join-Path $ReleaseDir "NexusGraphPro"
Clear-GeneratedDirectory $RelApp $ReleaseDir
Copy-Item $Dist $RelApp -Recurse
$shortVer = ($Version -split '\.')[0..2] -join '.'
$zip = Join-Path $ReleaseDir "NexusGraphPro-$shortVer-portable-x64.zip"
if (Test-Path $zip) { Remove-Item $zip -Force }
Compress-Archive -Path $RelApp -DestinationPath $zip
Note "Portable app: $RelApp"
Note "Portable ZIP: $zip"

# ------------------------------------------------------------------ MSIX
Step "Locating Windows SDK tools"
$makeappx = Find-SdkTool "makeappx.exe"
$makepri = Find-SdkTool "makepri.exe"
$signtool = Find-SdkTool "signtool.exe"
if (-not $makeappx) { Fail "makeappx.exe not found. Install the Windows 10/11 SDK (it is free) and run again." }
Note "makeappx: $makeappx"
if ($makepri) { Note "makepri:  $makepri" } else { Note "makepri not found: plain (unscaled) logo assets will be used." }

Step "Staging the package layout"
$Stage = Join-Path $BuildDir "msix"
Clear-GeneratedDirectory $Stage $BuildDir
New-Item -ItemType Directory -Force -Path (Join-Path $Stage "Assets") | Out-Null
Copy-Item $Dist (Join-Path $Stage "NexusGraphPro") -Recurse
Copy-Item (Join-Path $AssetsSrc "*.png") (Join-Path $Stage "Assets")

$template = Get-Content -Raw -Encoding UTF8 (Join-Path $Source "packaging\AppxManifest.template.xml")
$manifest = $template
$manifest = $manifest.Replace("{{IDENTITY_NAME}}", [System.Security.SecurityElement]::Escape($IdentityName))
$manifest = $manifest.Replace("{{PUBLISHER}}", [System.Security.SecurityElement]::Escape($Publisher))
$manifest = $manifest.Replace("{{VERSION}}", $Version)
$manifest = $manifest.Replace("{{DISPLAY_NAME}}", [System.Security.SecurityElement]::Escape($DisplayName))
$manifest = $manifest.Replace("{{PUBLISHER_DISPLAY_NAME}}", [System.Security.SecurityElement]::Escape($PublisherDisplayName))
if ($manifest -match '\{\{') { Fail "Unreplaced token in the manifest template." }
[System.IO.File]::WriteAllText((Join-Path $Stage "AppxManifest.xml"), $manifest, (New-Object System.Text.UTF8Encoding($false)))
[xml]$check = Get-Content -Raw (Join-Path $Stage "AppxManifest.xml")
Note "Manifest written and parsed as XML (Identity $($check.Package.Identity.Name), version $($check.Package.Identity.Version))"

function Use-PlainAssets {
    Get-ChildItem (Join-Path $Stage "Assets") -File | Where-Object { $_.Name -match '\.(scale|targetsize)-' } | Remove-Item -Force
    Remove-Item (Join-Path $Stage "resources.pri") -ErrorAction SilentlyContinue
    Note "Using plain logo assets (no resources.pri)."
}

$priOk = $false
if ($makepri) {
    Step "Indexing scaled logo assets (makepri)"
    $priRoot = Join-Path $BuildDir "pri"
    Clear-GeneratedDirectory $priRoot $BuildDir
    New-Item -ItemType Directory -Force -Path (Join-Path $priRoot "Assets") | Out-Null
    # only qualified files go into the PRI project (unqualified copies are the fallback set)
    Get-ChildItem (Join-Path $Stage "Assets") -File | Where-Object { $_.Name -match '\.(scale|targetsize)-' } |
        Copy-Item -Destination (Join-Path $priRoot "Assets")
    Copy-Item (Join-Path $Stage "AppxManifest.xml") $priRoot
    Push-Location $priRoot
    try {
        & $makepri createconfig /cf priconfig.xml /dq en-US /pv 10.0.0 /o | Out-Null
        if ($LASTEXITCODE -eq 0) {
            & $makepri new /pr $priRoot /cf (Join-Path $priRoot "priconfig.xml") /mn (Join-Path $priRoot "AppxManifest.xml") /of (Join-Path $priRoot "resources.pri") /o | Out-Null
        }
        $priOk = ($LASTEXITCODE -eq 0) -and (Test-Path (Join-Path $priRoot "resources.pri"))
    } catch {
        $priOk = $false
    } finally { Pop-Location }
    if ($priOk) {
        Copy-Item (Join-Path $priRoot "resources.pri") $Stage
        # keep only the qualified variants for logos that have them
        Get-ChildItem (Join-Path $Stage "Assets") -File | Where-Object { $_.Name -notmatch '\.(scale|targetsize)-' } | ForEach-Object {
            $base = [System.IO.Path]::GetFileNameWithoutExtension($_.Name)
            if (Get-ChildItem (Join-Path $Stage "Assets") -File -Filter "$base.scale-*" -ErrorAction SilentlyContinue) { Remove-Item $_.FullName -Force }
        }
        Note "resources.pri created; scaled assets are used."
    } else {
        Write-Host "    makepri failed (exit $LASTEXITCODE) - continuing with plain assets." -ForegroundColor Yellow
        Use-PlainAssets
    }
} else {
    Use-PlainAssets
}

Step "Packing the MSIX"
$suffix = ""
if ($LocalTest) { $suffix = "_LOCALTEST" }
$msix = Join-Path $PackageDir ("NexusGraphPro_{0}_x64{1}.msix" -f $Version, $suffix)
if (Test-Path $msix) { Remove-Item $msix -Force }
Invoke-Checked $makeappx @("pack", "/d", $Stage, "/p", $msix, "/o") "makeappx pack"
Note ("Package: {0} ({1:N1} MB)" -f $msix, ((Get-Item $msix).Length / 1MB))

Step "Verifying the package"
$verify = Join-Path $BuildDir "verify"
Clear-GeneratedDirectory $verify $BuildDir
Invoke-Checked $makeappx @("unpack", "/p", $msix, "/d", $verify, "/o") "makeappx unpack"
foreach ($needed in @("AppxManifest.xml", "NexusGraphPro\NexusGraphPro.exe", "AppxSignature.p7x")) {
    $p = Join-Path $verify $needed
    if ($needed -eq "AppxSignature.p7x") {
        if (Test-Path $p) { Note "Signed package (unexpected for a Store upload)." } else { Note "Unsigned package: correct for Store upload (Microsoft signs it)." }
        continue
    }
    if (-not (Test-Path $p)) { Fail "Missing in package: $needed" }
    Note "OK: $needed"
}
if (-not ((Test-Path (Join-Path $verify "Assets\StoreLogo.png")) -or ((Test-Path (Join-Path $verify "resources.pri")) -and (Test-Path (Join-Path $verify "Assets\StoreLogo.scale-100.png"))))) { Fail "Missing Store logo or resource index." }
[xml]$m = Get-Content -Raw (Join-Path $verify "AppxManifest.xml")
if ($m.Package.Identity.Publisher -ne $Publisher) { Fail "Publisher mismatch inside the package." }
$caps = @($m.Package.Capabilities.ChildNodes | ForEach-Object { $_.Name })
Note ("Capabilities: " + ($caps -join ", "))
$hash = (Get-FileHash $msix -Algorithm SHA256).Hash
Note "SHA256: $hash"

if ($SideloadCert) {
    Step "Creating a self-signed copy for local installation (optional)"
    if (-not $signtool) { Fail "signtool.exe not found (Windows SDK)." }


    $cert = New-SelfSignedCertificate -Type Custom -KeyExportPolicy NonExportable -Subject $Publisher -KeyUsage DigitalSignature `
        -FriendlyName "NexusGraph Pro local test" -CertStoreLocation "Cert:\CurrentUser\My" `
        -TextExtension @("2.5.29.37={text}1.3.6.1.5.5.7.3.3", "2.5.29.19={text}")
    $cer = Join-Path $PackageDir "NexusGraphPro_test.cer"
    try {
    Export-Certificate -Cert "Cert:\CurrentUser\My\$($cert.Thumbprint)" -FilePath $cer | Out-Null
    $side = $msix.Replace(".msix", "_sideload.msix")
    Copy-Item $msix $side -Force
    Invoke-Checked $signtool @("sign", "/fd", "SHA256", "/sha1", $cert.Thumbprint, "/s", "My", $side) "signtool"
    } finally {
        Remove-Item -LiteralPath "Cert:\CurrentUser\My\$($cert.Thumbprint)" -DeleteKey -Force
    }
    Note "Sideload package: $side"
    Note "Trust it once (administrator PowerShell): Import-Certificate -FilePath `"$cer`" -CertStoreLocation Cert:\LocalMachine\TrustedPeople"
}

if ($Installer) {
    Step "Building the classic installer (Inno Setup, optional)"
    $iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (-not $iscc) { Note "Inno Setup 6 not found - skipped." }
    else {
        Invoke-Checked $iscc @("/DAppVersion=$shortVer", "/DDistDir=$Dist", "/DOutDir=$ReleaseDir", (Join-Path $Source "installer\setup.iss")) "Inno Setup"
        Note "Installer written to $ReleaseDir"
    }
}

if ($RunWack) {
    Step "Windows App Certification Kit (requires an administrator PowerShell)"
    $appcert = "${env:ProgramFiles(x86)}\Windows Kits\10\App Certification Kit\appcert.exe"
    if (-not (Test-Path $appcert)) { Fail "WACK is unavailable." }
    else {
        $wackReport = Join-Path $PackageDir "WACK_report.xml"
        if (-not $SideloadCert) { Fail "Run WACK on the locally signed package with -SideloadCert, or use WACK separately in the test VM." }
        Invoke-Checked $appcert @("test", "-appxpackagepath", $side, "-reportoutputpath", $wackReport) "WACK"
        Note "WACK report: $wackReport (exit $LASTEXITCODE)"
    }
}

$Report.Insert(0, "NexusGraph Pro package verification - $(Get-Date -Format 'yyyy-MM-dd HH:mm')")
$Report.Add("")
$Report.Add("Upload to Partner Center: $msix")
if ($LocalTest) { $Report.Add("WARNING: LOCAL TEST identity - rebuild with -IdentityName before uploading.") }
$Report | Set-Content -Encoding UTF8 (Join-Path $PackageDir "PACKAGE_VERIFICATION.txt")
Write-Host ""
Write-Host "Done. Package: $msix" -ForegroundColor Green
if ($LocalTest) { Write-Host "Reminder: this is a LOCAL TEST package. Rebuild with -IdentityName before uploading." -ForegroundColor Yellow }
