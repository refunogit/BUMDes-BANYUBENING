@echo off
REM ====================================================================
REM  BUMDes Banyu Bening — Launcher Windows (mode pengembangan)
REM  Menjalankan aplikasi tanpa membuka browser bila pywebview terpasang.
REM ====================================================================
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
  set "PY=.venv\Scripts\python.exe"
) else (
  set "PY=python"
)

echo Memulai BUMDes Banyu Bening...
"%PY%" -m bumdes.app %*
if errorlevel 1 (
  echo.
  echo Aplikasi berhenti dengan kode kesalahan %errorlevel%.
  pause
)
endlocal
