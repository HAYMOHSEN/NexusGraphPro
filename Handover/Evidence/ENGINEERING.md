# Engineering changes and test scope

The supplied distribution contained source, Microsoft Store artwork and historical test reports. Its Package and Release directories contained instructions only. There was no Git repository or CI workflow. Baseline/original.zip in the working project preserves the supplied files. The publish boundary was local engineering and release preparation.

## Initial Windows findings

The baseline suite on Windows passed 124 of 129 tests. Bilingual search and the Arabic sample workflow failed, and two checks of the sample index disagreed with the expected results. The original Arabic filenames displayed corrupted characters. The Qt application already provided eight navigable screens, a separate document parser process, SQLite indexing, bilingual search and Radar comparisons. These workflows and the existing brand were retained.

## Changes

- Restored eight Arabic sample filenames using the names in the source generator. Installing samples again preserves files that the user has edited.
- Preserved previously indexed documents when an enumeration is cancelled or omits a still-present file. Failed reads can be retried, and files over the configured size limit are rejected before hashing.
- Limited database corruption recovery to SQLite's corruption and invalid-database errors. Failure to move a damaged database no longer triggers deletion. Startup preserves the old 1.x database and lock files.
- Made Radar and Metrics text exports use a unique temporary file in the destination directory with a final atomic replacement.
- Added a compact navigation rail, accessible names and tooltips at small widths. Wide content in scrollable pages can be reached horizontally. Help opens a bundled bilingual privacy policy.
- Pinned the Windows build environment. Corrected manifest substitution and qualified-logo verification. Removed the redundant unpacked DOCX template that blocked MakeAppx. Isolated DLL discovery from the host PATH after a frozen launch exposed an incompatible ICU library. Excluded unused Qt PDF and virtual keyboard modules. Included upstream license files, the GNU license texts, and PDFium dependency notices.
- Created Store descriptions, feature lists, captions and release notes in English and Arabic. Captures use the running Windows Qt interface and bundled demonstration files.

## Scope of evidence

The native source suite covers all eight screens, indexing, search, Radar, reports, file parsers, graph and metrics exports, language/theme changes, and persistent local data. The native suite passed 133 of 133. See windows-tests.xml. Bilingual navigation at a requested 980 × 640 logical window size passed at effective device-pixel ratios of 1.00, 1.25, 1.50 and 2.00. This is an automated navigation test. Narrator announcements and cross-monitor transitions require manual review.

Store image verification decoded 134 supplied or refreshed images and checked the manifest assets. The delivered listing uses sixteen current Windows source-build captures, eight per language. Captures are 2400 × 1350 or 1923 × 1055. The optional promotional graphics from the original project are outside the submission handover.

The packaged smoke test unpacks the actual MSIX with MakeAppx, launches its executable and parser helper under an isolated profile, opens a library in a mixed-script path, checks all seven supported sample formats are indexed, launches a second instance, closes normally, relaunches and checks the input hashes. It does not simulate Store acquisition. See the package-specific logs for actual results.

No speed, hardware accessibility or clean-install claims are inferred from these tests. The target floor is x64 Windows 10 1809. The observed environment was x64 Windows 11 build 26200, CPython 3.12.10, PySide6 6.12.1 and PyInstaller 6.22.3 with SDK 10.0.28000.0.

On 4 December the signed MSIX installed, launched from Start and indexed the sample library under a standard account on licensed Windows 11. The original candidate returned WARNING. The full elevated WACK run on the rebuilt package returned **PASS**. Of 24 checks, 23 passed, including high-DPI awareness. The only failure was the optional Blocked executables check. Its 37 messages match the original investigation. [Clean Windows evidence](CLEAN-WINDOWS.md)
