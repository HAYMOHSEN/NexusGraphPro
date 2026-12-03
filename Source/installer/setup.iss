; NexusGraph Pro - classic installer for direct (non-Store) distribution. Built by build_store.ps1 -Installer.
; The Microsoft Store uses the MSIX package instead; you do not need this file for the Store.
#ifndef AppVersion
  #define AppVersion "2.0.0"
#endif
#ifndef DistDir
  #define DistDir "..\..\Build\dist\NexusGraphPro"
#endif
#ifndef OutDir
  #define OutDir "..\..\Release"
#endif
#define AppName "NexusGraph Pro"
#define AppPublisher "Jotech"
#define AppExe "NexusGraphPro.exe"

[Setup]
AppId={{D4F7A218-9C30-4B11-8E65-2A7F9C10B4E3}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL=https://getjotech.com
AppSupportURL=https://haymohsen.github.io/NexusGraphPro/support
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutDir}
OutputBaseFilename=NexusGraphPro-Setup-{#AppVersion}
SetupIconFile=..\assets\NexusGraphPro.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
MinVersion=10.0.17763

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
