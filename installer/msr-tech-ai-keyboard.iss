#define AppName "MSR Tech AI Keyboard"
#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif
#define AppPublisher "MSR Tech"
#define AppExeName "MSR Tech AI Keyboard.exe"

[Setup]
AppId={{B6D34B88-DF67-4B5E-9D23-CE4F3C7D21A9}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={localappdata}\Programs\MSR Tech\AI Keyboard
DefaultGroupName=MSR Tech AI Keyboard
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist\installer
OutputBaseFilename=MSR-Tech-AI-Keyboard-Setup-{#AppVersion}-x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64
UninstallDisplayIcon={app}\{#AppExeName}
SetupLogging=yes

[Files]
Source: "..\dist\MSR Tech AI Keyboard\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Icons]
Name: "{autoprograms}\MSR Tech AI Keyboard"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\MSR Tech AI Keyboard"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Launch MSR Tech AI Keyboard"; Flags: postinstall nowait skipifsilent
