# Build and test NexusGraph Pro 2.0.0

Use the source ZIP from the handover. Extract into a short local path, for example C:\dev\NexusGraphPro, keeping Source and StoreAssets side by side. Use 64-bit Windows, x64 CPython 3.12 (tested with 3.12.10), PowerShell 7, and the Windows SDK x64 tools (tested with 10.0.28000.0). The builder needs PyPI access on first setup. Customers run the bundled interpreter and Qt libraries. Windows 10 1809 is the declared floor and requires a separate compatibility test.

From the extracted root run:

```powershell
.\Source\packaging\build_store.ps1 -IdentityName 'Jotech.NexusGraphPro' -Publisher 'CN=73B709AB-BF94-4318-AE43-BAAA136F59D9' -PublisherDisplayName 'Jotech' -DisplayName 'NexusGraph Pro' -Version '2.0.0.0' -SideloadCert
.\Build\venv\Scripts\python.exe Source\packaging\test_release.py Package\NexusGraphPro_2.0.0.0_x64.msix
```

The script creates Build/venv, installs the pinned Windows dependency set, runs pytest, builds the frozen application, packs the MSIX and unpacks it for verification. The optional sideload switch signs a copy using a temporary nonexportable key and exports the public certificate. Omitting the identity produces a local-development identity. Only the unsigned Store-identity package belongs in Partner Center. Rebuilds contain timestamps and a freshly generated test certificate, so compare the supplied checksums against the delivered files. A new build needs its own validation.

For a native Qt test run, set QT_QPA_PLATFORM to windows and PYTHONUTF8 to 1, then run Build/venv/Scripts/python.exe -m pytest -q Source/tests. To capture the current UI, run the following from the extracted root after setup:

```powershell
.\Build\venv\Scripts\python.exe Source\tools\make_screenshots.py en StoreAssets\Screenshots\English
.\Build\venv\Scripts\python.exe Source\tools\make_screenshots.py ar StoreAssets\Screenshots\Arabic
```

## Clean Windows acceptance

1. Snapshot a clean x64 VM. Test the declared minimum Windows version as well as a current Windows 11 build. Use a standard user for the application. Install no Python, Qt, or build tools.
2. Compare hashes with SHA256SUMS.txt. On the VM only, import Local-test/NexusGraphPro_test.cer into LocalMachine/TrustedPeople from an administrator PowerShell. Install the matching signed MSIX with Add-AppxPackage from the test user's PowerShell. Launch from Start.
3. Add the sample library, search and open a result, compare the sample draft, export HTML and CSV, and open both exports. Check the Library, Metrics and Knowledge Map pages. Switch language and theme. Quit through the tray, restart, and verify settings, library and check history.
4. Use a temporary source folder with a non-Latin path. Edit, rename, remove and rescan a document. Interrupt indexing, restart and confirm existing documents remain searchable. Tab through the primary actions with Narrator on. Try 100%, 125%, 150% and 200% Windows display settings.
5. If a prior production version exists, snapshot its populated profile and install the candidate over it. Confirm migration and source-file checksums. Uninstall the test package and check data-folder, exported report, sample-file and original-document retention. Revert the VM snapshot to remove certificate trust.
6. On a matching test VM with the Windows App Certification Kit installed, use an elevated PowerShell to run the following against the signed copy. Inspect the XML for failed tests and retain the report beside the candidate hash.

```powershell
& "${env:ProgramFiles(x86)}\Windows Kits\10\App Certification Kit\appcert.exe" test -appxpackagepath (Resolve-Path .\Local-test\NexusGraphPro_2.0.0.0_x64_sideload.msix) -reportoutputpath "$PWD\WACK.xml"
```
