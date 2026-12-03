# Clean Windows validation

## Rebuilt DPI candidate

The signed x64 candidate has SHA-256 `5f780a3b92a117b5080987af632177263551d6c23297b0ceaf7e96845cdc8a80` and signer thumbprint `3D98C66C44F9AF00D9CA36C6170120BED85635AA`. Version 2.0.0.0 and the application identity were retained. The executable manifest in the MSIX declares PerMonitorV2 and the true/pm fallback. On both launches of the unpacked signed payload, Windows reported a PerMonitorV2 awareness context for the visible main window (GetWindowDpiAwarenessContext and AreDpiAwarenessContextsEqual). GetDpiForWindow returned 120 DPI (125%). The app indexed all seven sample formats and exited normally on both runs. This measures one display. [Runtime log](runtime-dpi.log)

The full elevated WACK run on the rebuilt package returned **PASS**. Of 24 checks, 23 passed, including high-DPI awareness. The only failure was the optional Blocked executables check. Its 37 messages match the original investigation. WACK 10.0.28000.2957 tested the signed package on the licensed Windows 11 evaluation VM on 4 December 2026. The XML reports a full run and zero warnings. The guest verified the package hash and matched the signer thumbprint. Its separate PowerShell Authenticode status was `UnknownError`. Both the WACK reset and test commands exited with code 0. Partner Center certification and cross-monitor behavior remain unverified. [All 24 WACK results](WACK-DPI-results.json) [Investigation of the original 37 findings](BLOCKED-EXECUTABLES.md)

## Original candidate on 4 December 2026

**The signed MSIX installed and launched as a standard user. The final elevated Windows App Certification Kit (WACK) report returned WARNING.** It recorded 22 passes, one optional failure and one warning across 24 checks. No required check failed. Partner Center certification is still pending.

### Windows activation and standard-user test

- Windows 11 Enterprise Evaluation x64 reported build 26300 and Windows licensing status 1 (licensed). The administrator preflight succeeded. The guest was disconnected from the network for the package and WACK tests.
- The test administrator imported the matching public certificate into the guest’s LocalMachine/TrustedPeople store. Its thumbprint was `11288B6E4F2EB93F236505812685B281EF46DC05`. The signed MSIX SHA-256 was `59691637b7c6130d90214230a599f901cd0e0ac4706664e23b99f2d6b670c9d7`.
- Before the kit was installed, the dedicated non-administrator account `NexusReader` installed the MSIX with `Add-AppxPackage`. Windows registered `Jotech.NexusGraphPro_2.0.0.0_x64__7ftfft0yzbp2p` with status `Ok`.
- The first probe received access denied when it tried to start the executable directly from its installation directory. On NexusReader’s own desktop, the registered Start entry `Jotech.NexusGraphPro_7ftfft0yzbp2p!NexusGraphPro` opened a responding **NexusGraph Pro** window owned by NexusReader. The sample library indexed seven documents, 18 passages and 45 numeric facts offline. The app reported zero files needing attention. [Standard-user sample library](standard-user-samples.png)

### Elevated WACK

Both full command-line runs used WACK 10.0.28000.2957 against the same signed package. Both processes exited with code 0. The verdicts below are from the XML.

| Guest configuration | XML verdict | Pass | Fail | Warning |
| --- | --- | ---: | ---: | ---: |
| Four WACK components installed | FAIL | 16 | 7 | 1 |
| Matching Windows SDK Store Apps, Contracts and Metadata components added | **WARNING** | **22** | **1** | **1** |

The first run could not initialize the Windows Runtime metadata validator. The kit reported a missing platform metadata directory for six checks. After installing the matching SDK components and verifying that the versioned Windows.winmd existed, all six passed on the unchanged MSIX.

| Remaining finding | XML result | Follow-up before submission |
| --- | --- | --- |
| Blocked executables | FAIL, optional | Review the 37 static findings. WACK lists process-launch API imports and string matches in the app executable, bundled runtimes and resources. The scan does not establish that the app ran the named commands. Document intended process launches and investigate unexpected references. |
| High-DPI awareness | WARNING, non-optional | WACK did not detect a PerMonitorV2 declaration or a recognized DPI-awareness call in NexusGraphPro.exe. Review the frozen executable’s manifest and validate the packaged UI across monitors. |

The per-test extract preserves all 48 test results, optional flags and messages from the two XML files. The original XML files remain local. The final XML SHA-256 is `fbfc02033f10067ae754caac27b85b86401da3e1e6ab6464dcc3c0f90a2c6f73`. [WACK result extract](WACK-results.json)

### Remaining coverage and owner decisions

Windows 10 1809, upgrade from a prior release where applicable, uninstall retention, Narrator and cross-monitor behavior remain unverified. Confirm the public privacy URL and support contact, review third-party notices and corresponding-source delivery, and complete the reserved name, version and commercial settings in Partner Center. [Submission checklist](../START_HERE.md)

## Earlier attempt on 3 December 2026

The initial VM rejected the signed MSIX with `0x800B0109` before the test certificate was trusted. Its evaluation license showed as expired, and it had no enabled administrator. The kit’s Native Components MSI returned `1603` and generated no certification XML. A separate blank-disk installation subsequently reached Windows first-run setup and was used for the 4 December run. [Initial deployment](clean-deployment.png) and [initial kit installation](clean-wack-installer.png)
