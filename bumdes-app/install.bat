@echo off
REM ====================================================================
REM  BUMDes Banyu Bening — Pemasangan sekali klik (Windows)
REM  Membuat virtual environment lokal + memasang dependensi offline.
REM ====================================================================
setlocal
cd /d "%~dp0"
echo ============================================================
echo   PEMASANGAN BUMDES BANYU BENING
echo ============================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo [X] Python tidak ditemukan. Pasang Python 3.10-3.12 dari python.org
  echo     dan pastikan opsi "Add Python to PATH" dicentang.
  pause
  exit /b 1
)

if not exist ".venv" (
  echo [1/3] Membuat virtual environment...
  python -m venv .venv
)

echo [2/3] Memasang dependensi...
".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo [X] Gagal memasang dependensi. Periksa koneksi saat instalasi awal.
  pause
  exit /b 1
)

echo [3/3] Menyiapkan database...
".venv\Scripts\python.exe" -c "import sys; sys.path.insert(0,'.'); from bumdes.app import prepare_database; print(prepare_database())"

echo.
echo ============================================================
echo   SELESAI. Jalankan aplikasi dengan run.bat
echo   Login awal: admin / admin123
echo ============================================================
pause
endlocal
