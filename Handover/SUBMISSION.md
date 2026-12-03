# Manual Microsoft Store submission

Use the files in this handover for NexusGraph Pro 2.0.0. Start after the outstanding checks in START_HERE.md pass.

1. Open your existing **NexusGraph Pro** product. Verify the reserved display name, identity **Jotech.NexusGraphPro**, publisher **CN=73B709AB-BF94-4318-AE43-BAAA136F59D9**, and publisher display name **Jotech**. Confirm version **2.0.0.0** is available for x64. Retain your existing pricing, markets, trial, and release timing. If these are undefined, choose them yourself.
2. Under **Packages**, select the unsigned candidate in the handover Package folder. This is a packaged Windows desktop app for x64, targeting Windows build 17763 or later. Microsoft signs accepted Store packages. Keep the signed sideload copy in Local-test for your test machines.
3. Under **Properties**, choose the appropriate productivity category. Enter the owner-confirmed, publicly accessible privacy-policy URL and support contact. Materials contains the bilingual policy and support page drafts. Review the contact and effective date before hosting. Complete the age-rating questionnaire according to actual functionality. Account creation, advertising, messaging, and in-app purchases are absent.
4. Under **Store listings**, use en-US and ar-SA. Paste Description, Short-description, each Features line and each Search-terms line in the corresponding fields. Choose the reserved app name. Use Release-notes for an update. Add the matching language's desktop screenshots from Materials/Screenshots, with captions in numeric order. The 300 × 300 tile icon is in Materials. The package carries its manifest logos.
5. For **runFullTrust**, explain that the desktop executable and its parser helper read user-selected files and folders, maintain a local SQLite index, monitor selected folders and provide notification-area controls. Processing runs with the user's privileges.
6. In **Notes for certification**, explain that reviewers can choose “Try the sample library”, open Contradiction Radar and choose “Check the sample draft”. Compare both source passages for a discrepancy. Search for “electrolyzer efficiency”, explore the Knowledge Map, and export a Radar report. In Settings, select Arabic to test RTL navigation. Use the notification area's Quit command to exit.
7. Review account-dependent fields and select your intended publication timing. You control the submission and publishing steps.

## Microsoft requirements checked

Desktop screenshots use PNG, at least 1366 × 768 pixels, at most 50 MB per file. One screenshot is required, and up to ten desktop captures can be uploaded. Each supplied language has eight. The listing includes a description and concise features. The MSIX Packages page accepts an .msix file.

- [MSIX package requirements](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/app-package-requirements?pivots=store-installer-msix)
- [Upload MSIX packages](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/upload-app-packages)
- [Listing fields](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/add-and-edit-store-listing-info)
- [Screenshot and image requirements](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/screenshots-and-images)
- [Microsoft Store readiness checklist](https://learn.microsoft.com/en-us/windows/apps/publish/store-readiness-checklist)
