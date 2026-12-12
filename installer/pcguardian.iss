; Inno Setup script for PC Guardian. Build: iscc installer\pcguardian.iss
; Requires the PyInstaller output in ..\dist\PCGuardian (see installer\build.ps1).
#define MyAppName "PC Guardian"
#define MyAppVersion "1.0.0"
#define MyAppExe "PCGuardian.exe"

[Setup]
AppId={{7C1E5A52-3B0D-4C6E-9A41-5D2F8E6B1A90}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=PC Guardian contributors
DefaultDirName={localappdata}\Programs\PC Guardian
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist-installer
OutputBaseFilename=PCGuardian-Setup
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#MyAppExe}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Files]
Source: "..\dist\PCGuardian\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{userprograms}\PC Guardian Settings"; Filename: "{app}\{#MyAppExe}"; Parameters: "--settings"

[Run]
Filename: "{app}\{#MyAppExe}"; Parameters: "--wizard"; Description: "Run PC Guardian first-time setup"; Flags: postinstall nowait skipifsilent; Check: NeedsSetup
Filename: "{app}\{#MyAppExe}"; Parameters: "--agent --no-initial-capture"; Flags: nowait runhidden; Check: not NeedsSetup

[UninstallRun]
Filename: "{app}\{#MyAppExe}"; Parameters: "--cleanup"; RunOnceId: "PCGuardianCleanup"; Flags: waituntilterminated runhidden

[Code]
function NeedsSetup: Boolean;
begin
  Result := not FileExists(ExpandConstant('{localappdata}\PCGuardian\config.json'));
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    if MsgBox('Also delete PC Guardian settings, event records and logs?' + #13#10 +
              'Your saved photographs are never deleted automatically.',
              mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(ExpandConstant('{localappdata}\PCGuardian'), True, True, True);
  end;
end;
