# Investigation of the 37 WACK blocked-executable findings

The original signed 2.0.0.0 x64 package had SHA-256 `59691637b7c6130d90214230a599f901cd0e0ac4706664e23b99f2d6b670c9d7`. WACK 10.0.28000.2957 reported ten process-launch API references and 27 file-and-string matches in its optional **Blocked executables** test. We located all 37 in the signed archive and reviewed the application's Windows process-launch paths. The kit supplies file names and search terms but no call stacks, offsets or runtime commands. [Original WACK messages](WACK-results.json)

## Process-launch APIs

| Packaged component | API references | Evidence |
| --- | --- | --- |
| PyInstaller launcher, NexusGraphPro.exe | CreateProcessW | Kernel32 import |
| CPython, python312.dll | CreateProcessW, ShellExecuteW | Kernel32 import. CPython resolves ShellExecuteW at runtime for os.startfile. |
| Qt Core, Qt6Core.dll | CreateProcessW, ShellExecuteExW | Kernel32 and Shell32 imports |
| Qt Windows platform plugins, qdirect2d.dll and qwindows.dll | CreateProcessW, ShellExecuteW in each DLL | Four Kernel32 and Shell32 imports |
| Qt software OpenGL renderer, opengl32sw.dll | CreateProcessW | Kernel32 import |

Nine references were verified in the packaged PE import tables. The tenth matches CPython's dynamic lookup in its Windows implementation of os.startfile. These APIs can start processes. Their presence identifies a capability but does not identify a target executable. [CPython implementation](https://github.com/python/cpython/blob/3.12/Modules/posixmodule.c)

The app spawns a copy of its frozen process for document parsing. The **Open** action asks Windows to open the selected document in its associated application. **Show in folder** invokes Explorer to select a file or opens the selected folder. The About page uses the system handlers for its bundled privacy policy and support email. Review of these call sites found no explicit invocation of a utility named by the 27 string findings. The user's Windows file associations determine which external app opens a document. This review did not trace every path through the third-party libraries. [Parser](../../Source/src/nexusgraph/core/safe_parse.py) · [Windows file actions](../../Source/src/nexusgraph/ui/widgets.py) · [About page](../../Source/src/nexusgraph/ui/pages/about.py)

## String matches

The table accounts for one WACK message per token per file. Inspection searched the original packaged bytes for the exact reported case in ASCII and UTF-16LE, then mapped matches to PE sections or resource data. Examples below show representative occurrences. WACK can report one message for a token that occurs many times.

| Packaged file | Exact tokens | Representative byte context |
| --- | --- | --- |
| NexusGraphPro.exe | dnx, ReG, cdB, cmD | All four occur in binary data appended after the PE sections. The first cmD is at file offset 0x47f91f. |
| libcrypto-3.dll and libssl-3.dll | cmd in each | OpenSSL identifiers include ENGINE_cmd_is_executable and SSL_CONF_cmd. |
| python312.dll | cSI, cmd | cSI occurs in machine code. Read-only data includes the parameter show_cmd. |
| unicodedata.pyd | CSI, BASH | Both occur in the Unicode name tables, including FACSIMIL and BASHKI. |
| _socket.pyd | cmd | The ioctl method documents its cmd argument. |
| etree.cp312-win_amd64.pyd and objectify.cp312-win_amd64.pyd | reg, cMd in each | lxml read-only data includes registered/regexp text and the same byte sequence MaMbMcMdMe in both modules. |
| bit_generator.cp312-win_amd64.pyd | reg | NumPy read-only data includes the phrase “regardless of”. |
| default.pptx | cdB | Three bytes at offset 0x35ae in the packaged PowerPoint template. |
| pdfium.dll | REG, CDB | REG occurs in machine code. CDB appears in binary read-only data. |
| opengl32sw.dll | CSI, Reg | CSI occurs in machine code. Read-only data includes fixupReg and readOpcodeRegister. |
| Qt6Core.dll | reG | Occurs within the symbol namedCaptureGroups, among other matches. |
| Qt6Gui.dll | CdB, reg, CMD, CSI | Machine code contains CdB. Read-only data includes registered and consecutive short codes such as CMC, CMD, CMG and CSE, CSI, CSL. |
| qtbase_sv.qm | reg | The Swedish Qt translation resource includes source strings containing Aggregate and regular expression. |

The original kit verdict for this check remains an optional failure. The file-level evidence supports retaining these dependencies and providing the findings to a certification reviewer if requested. It does not establish that the matched utilities ran.
