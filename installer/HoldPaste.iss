; Inno Setup script: a normal installer with an uninstaller, Start menu entry and no admin rights.
; Built by the release workflow:  ISCC /DAppVersion=1.0.0 installer\HoldPaste.iss
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{AD561BDF-B086-4188-B687-46235F919C26}
AppName=HoldPaste
AppVersion={#AppVersion}
AppVerName=HoldPaste {#AppVersion}
AppPublisher=ahoracapzy
AppPublisherURL=https://github.com/ahoracapzy/HoldPaste
AppSupportURL=https://github.com/ahoracapzy/HoldPaste/issues
AppUpdatesURL=https://github.com/ahoracapzy/HoldPaste/releases
AppMutex=HoldPaste.lock
DefaultDirName={localappdata}\Programs\HoldPaste
DefaultGroupName=HoldPaste
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=HoldPaste-Setup
SetupIconFile=..\holdpaste.ico
UninstallDisplayIcon={app}\HoldPaste.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no
LicenseFile=..\LICENSE

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "..\dist\HoldPaste.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\HoldPaste"; Filename: "{app}\HoldPaste.exe"
Name: "{autodesktop}\HoldPaste"; Filename: "{app}\HoldPaste.exe"; Tasks: desktopicon

[Registry]
; remove the "start with Windows" entry when the program is uninstalled
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "HoldPaste"; Flags: uninsdeletevalue dontcreatekey

[Run]
Filename: "{app}\HoldPaste.exe"; Description: "Start HoldPaste"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: files; Name: "{app}\HoldPaste.exe.old"
Type: files; Name: "{app}\HoldPaste.exe.new"
