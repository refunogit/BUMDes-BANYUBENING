; Inno Setup 6 — BUMDes Banyu Bening POS & Akuntansi
; Bangun setelah: pyinstaller bumdes.spec

#define AppName "BUMDes Banyu Bening"
#define AppVersion "4.0"
#define AppPublisher "BUMDes Banyu Bening"
#define AppExeName "BUMDesBanyuBening.exe"

[Setup]
AppId={{7D48F6A1-2A51-4B18-A84F-B1B2C3D4E5F6}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={localappdata}\Programs\BUMDesBanyuBening
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=installer-output
OutputBaseFilename=BUMDesBanyuBening-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=assets\logo\bumdes.ico
CloseApplications=yes
RestartApplications=no
UninstallDisplayIcon={app}\{#AppExeName}

[Languages]
Name: "indonesian"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Buat ikon desktop"; GroupDescription: "Tambahan:"; Flags: unchecked

[Files]
Source: "dist\BUMDesBanyuBening\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\{#AppExeName}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Jalankan {#AppName}"; Flags: nowait postinstall skipifsilent

[Code]
function InitializeSetup(): Boolean;
begin
  Result := True;
  if not IsWin64 then
  begin
    MsgBox('Aplikasi memerlukan Windows 10/11 64-bit.', mbError, MB_OK);
    Result := False;
  end;
end;