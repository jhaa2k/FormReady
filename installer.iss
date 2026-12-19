; Compile this with Inno Setup 6.3+ after build.bat succeeds.
#define AppName "FormReady"
#define AppVersion "1.1.0"
[Setup]
AppId={{8B63BC18-CC70-441C-9D45-14F173C54E88}
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\FormReady
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=installer
OutputBaseFilename=FormReady_Setup_x64
SetupIconFile=assets\icon.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\FormReady.exe
LicenseFile=LICENSE-AGPL
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: unchecked
[Files]
Source: "dist\FormReady.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE-AGPL"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{group}\FormReady"; Filename: "{app}\FormReady.exe"
Name: "{userdesktop}\FormReady"; Filename: "{app}\FormReady.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\FormReady.exe"; Description: "Launch FormReady"; Flags: nowait postinstall skipifsilent
