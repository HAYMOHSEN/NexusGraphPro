# NexusGraph Pro 2.0.0 for Windows

**PREPARATION COMPLETE — SUBMISSION BLOCKED**

The owner-confirmed package identity is Jotech.NexusGraphPro, publisher CN=73B709AB-BF94-4318-AE43-BAAA136F59D9, publisher display name Jotech. The build retains the existing display name NexusGraph Pro and version 2.0.0.0. Confirm the reserved name and availability of this version in your account.

## Files to review

| Deliverable | Location in this folder |
| --- | --- |
| Unsigned x64 Store candidate | Package/NexusGraphPro_2.0.0.0_x64.msix |
| Installable test copy and public certificate | Local-test/ |
| Portable Windows build | Portable/NexusGraphPro-2.0.0-portable-x64.zip |
| Buildable source from commit 24ce2fdb2846a276ac89c5538c233bba43512e3c | NexusGraphPro-source.zip |
| File hashes | SHA256SUMS.txt |
| English and Arabic listings, captions and release notes | Listing/en-US/ and Listing/ar-SA/ |
| Windows screenshots, icons, privacy and support drafts, and third-party notices | Materials/ |
| Results, changes and limits of testing | Evidence/ENGINEERING.md and adjacent logs |

To try the application now, extract the entire portable ZIP and launch NexusGraphPro/NexusGraphPro.exe. Choose **Try the sample library**, then **Contradiction Radar** and **Check the sample draft**. Quit using the notification-area menu. On a clean VM, use the signed copy and its matching certificate as described in [Build and test](BUILD-AND-TEST.md). That guide also reproduces the build and checks from source.

## Verification and outstanding work

The final MSIX was packed and unpacked by the Windows SDK. Its application files launched and indexed seven sample formats across two sessions. The unpacked package also registered, launched from Start under its package identity and unregistered on the development PC. All 347 application files matched byte-for-byte across the unsigned MSIX, signed test package and portable ZIP. The native source suite passed 133 tests. All four effective scale-factor checks passed.

1. **The rebuilt x64 executable declares PerMonitorV2.** The 133 source tests passed. All 347 application files match across the rebuilt artifacts, and the unpacked signed payload indexed seven formats across two launches. The previous candidate installed and launched as a standard user on licensed Windows 11. The full elevated WACK run on the rebuilt package returned **PASS**. Of 24 checks, 23 passed, including high-DPI awareness. The only failure was the optional Blocked executables check. Its 37 messages match the original investigation. Minimum supported Windows, upgrade where applicable, uninstall retention, Narrator and cross-monitor behavior remain unverified. [Clean Windows test evidence](Evidence/CLEAN-WINDOWS.md) · [37 original findings](Evidence/BLOCKED-EXECUTABLES.md)
2. **Public privacy and support details.** Confirm the support mailbox in the supplied drafts and provide an owner-approved, reachable privacy URL. The app opens its bundled policy. Public hosting is an owner action.
3. **Redistribution and account fields.** Review the corresponding-source delivery obligations and third-party attributions in Materials/THIRD-PARTY.md. Confirm your reserved display name, package version, markets, price and any trial choices. The app contains no Store trial-enforcement or in-app purchase flow.

When these checks pass, use [Manual Store submission](SUBMISSION.md). The signed local-test copy and certificate are for your test environment. Only the unsigned candidate in Package belongs in the Store submission.
