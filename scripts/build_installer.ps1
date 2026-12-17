$ErrorActionPreference = "Stop"

Write-Host "Membangun UI dan aplikasi BUMDes Banyu Bening..."
npm run build:css
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python -m PyInstaller --noconfirm --clean bumdes.spec
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$iscc = Get-Command iscc -ErrorAction SilentlyContinue
if ($null -eq $iscc) {
  Write-Warning "Inno Setup (iscc) tidak ditemukan. Folder dist siap; installer dilewati."
  exit 0
}

& $iscc.Source installer.iss
exit $LASTEXITCODE