; Inno Setup recipe for the Windows installer. The version comes in from the build:  iscc /DAppVersion=1.2.0 installer.iss
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
[Setup]
AppId={{7C2E5B1A-4F3D-4C8E-9A61-5D2B8E0F3A47}
AppName=Say It Play It
AppVersion={#AppVersion}
AppPublisher=Shawn M. Clarady
AppPublisherURL=https://sclarady.github.io/sayitplayit/
AppSupportURL=https://github.com/sclarady/sayitplayit/issues
DefaultDirName={autopf}\Say It Play It
DefaultGroupName=Say It Play It
DisableProgramGroupPage=yes
LicenseFile=..\..\LICENSE
OutputDir=..\..\out
OutputBaseFilename=SayItPlayIt-{#AppVersion}-Setup
SetupIconFile=sayitplayit.ico
UninstallDisplayIcon={app}\SayItPlayIt.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Put an icon on the desktop"; Flags: unchecked

[Files]
Source: "..\..\dist\SayItPlayIt\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "..\..\CREDITS.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Say It Play It"; Filename: "{app}\SayItPlayIt.exe"
Name: "{autodesktop}\Say It Play It"; Filename: "{app}\SayItPlayIt.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\SayItPlayIt.exe"; Description: "Start Say It Play It now"; Flags: nowait postinstall skipifsilent
