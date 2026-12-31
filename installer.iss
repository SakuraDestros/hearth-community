[Setup]
AppId=HearthCommunityPreview04
AppName=Hearth Community 0.4
AppVersion=0.4.0
DefaultDirName={localappdata}\Programs\HearthCommunity-0.4
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
SetupIconFile=hearth.ico
OutputDir=release
OutputBaseFilename=HearthCommunity-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\HearthCommunity.exe
CloseApplications=no
[Files]
Source: "release\HearthCommunity.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.txt"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{userprograms}\Hearth Community 0.4"; Filename: "{app}\HearthCommunity.exe"
Name: "{userprograms}\Restore Hearth Community 0.4"; Filename: "{app}\HearthCommunity.exe"; Parameters: "--restore"
Name: "{userprograms}\Practice Hearth Community 0.4"; Filename: "{app}\HearthCommunity.exe"; Parameters: "--practice"
[Run]
Filename: "{app}\HearthCommunity.exe"; Description: "Open Hearth Community"; Flags: nowait postinstall skipifsilent
