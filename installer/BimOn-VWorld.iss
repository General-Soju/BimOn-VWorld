[Setup]
AppId=BimOn-VWorld-MCP
AppName=BimOn-VWorld MCP
AppVersion=1.1.3
AppPublisher=JungGeun Park
DefaultDirName={localappdata}\Programs\BimOn-VWorld
DefaultGroupName=BimOn-VWorld
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=BimOn-VWorld-Setup-1.1.3-x64
SetupIconFile=BimOn-VWorld.ico
UninstallDisplayIcon={app}\BimOn-VWorld-Manager.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "build\BimOn-VWorld\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "{localappdata}\BimOn-VWorld\config.json"; DestDir: "{app}"; Flags: external skipifsourcedoesntexist onlyifdoesntexist uninsneveruninstall
Source: "..\config.example.json"; DestDir: "{app}"; DestName: "config.json"; Flags: onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{group}\BimOn-VWorld"; Filename: "{app}\BimOn-VWorld-Manager.exe"; WorkingDir: "{app}"

[Run]
Filename: "{app}\BimOn-VWorld-Manager.exe"; Description: "BimOn-VWorld 연결 관리자 실행"; Flags: postinstall nowait skipifsilent

[UninstallRun]
Filename: "{app}\BimOn-VWorld.exe"; Parameters: "--unregister"; Flags: runhidden; RunOnceId: "RemoveBimOnVWorldMcp"

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  ExitCode: Integer;
begin
  if CurStep = ssPostInstall then
  begin
    if not Exec(ExpandConstant('{app}\BimOn-VWorld.exe'), '--register', ExpandConstant('{app}'),
                SW_HIDE, ewWaitUntilTerminated, ExitCode) or (ExitCode <> 0) then
      SuppressibleMsgBox('일부 MCP 설정을 등록하지 못했습니다. 설치 폴더의 registration.log를 확인하세요.',
                         mbError, MB_OK, IDOK);
  end;
end;
