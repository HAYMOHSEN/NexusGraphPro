# Clean Windows validation, 3 December 2026

**Store readiness remains blocked.** This run reached the Windows desktop and exercised signed package deployment. Application acceptance and certification remain pending.

## Clean Windows VM

Windows 11 Enterprise Evaluation x64 booted from a new virtual disk with networking disconnected. The desktop displayed build 26100 and an expired evaluation license. The test used a standard local user and a read-only virtual DVD. No Python, Qt, development SDK or preinstalled NexusGraph package was needed to reach the deployment attempt.

The signed test package was `NexusGraphPro_2.0.0.0_x64_sideload.msix`, SHA-256 `59691637b7c6130d90214230a599f901cd0e0ac4706664e23b99f2d6b670c9d7`. The unsigned Store candidate had SHA-256 `de34554c1648674a51eb118a7bd4fd523d47c7f8c02c67b3f5a830acb8bcaddd`. The release payload comparison matched all 347 application files.

`Add-AppxPackage` returned `0x800B0109`. Windows reported that the package signature chained to an untrusted root. The QA account was outside the local Administrators group, and its only member, the built-in Administrator, was disabled. Machine-wide trust for the supplied public test certificate therefore remained unset. The run ended before application launch, indexing, export, restart or uninstall. The package still needs a successful trusted installation from a standard user. [Deployment console capture](clean-deployment.png)

## Windows App Certification Kit

The offline Windows App Certification Kit 10.1.28000.2957 Native Components MSI returned Windows Installer exit code 1603. This code is generic. No more specific installer cause was verified. The guest never reached the package certification tests and produced no WACK XML. An earlier development-host attempt also required elevation. [Guest installer console capture](clean-wack-installer.png)

## Remaining submission work

Use a clean, valid Windows installation with an enabled administrator to import the supplied public certificate into LocalMachine/TrustedPeople. Install and launch the exact signed package from a standard account, complete the acceptance checks, then run WACK in an elevated interactive session and review its XML. The current results establish neither a certification pass nor a package certification failure. [Acceptance procedure](../BUILD-AND-TEST.md)

The owner still needs to confirm a reachable public privacy URL and support contact, review third-party notices and corresponding-source delivery, and complete the reserved display name, version availability and commercial settings in Partner Center. The declared Windows 10 1809 minimum, Narrator, and upgrade from a prior release where applicable remain outside the verified coverage.

## Fresh Microsoft evaluation retry

A separate Windows 11 Enterprise Evaluation x64 guest reached interactive first-run setup on 3 December 2026. The successful installation used a blank 80 GiB virtual disk, UEFI Secure Boot and a virtual TPM 2.0. Windows Setup reported build 26300.9457 on this media. On the successful disk, both Post SysPrep and WinDeploy returned success and Windows displayed its region selector after the requested reboot. The first installation attempt on a different blank disk stopped during first boot.

Windows account setup and activation are pending. Guest administrator access, certificate import, standard-user signed installation and launch, and elevated WACK all await verification. No new certification XML exists. The signed MSIX was rehashed on the host and matches the digest above. Release binaries remain local.
