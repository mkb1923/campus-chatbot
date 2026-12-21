@echo off
setlocal
set "PYTHONUTF8=1"
echo Campus V8 - 5055 ile 5059 arasi uygun port denenecek.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto setup
".venv\Scripts\python.exe" -c "import flask,defusedxml,pypdf" >nul 2>&1
if not errorlevel 1 goto ready
:setup
call Kurulum.cmd
if errorlevel 1 exit /b 1
:ready
".venv\Scripts\python.exe" -u launch.py %*
if errorlevel 1 (
  echo Campus baslatilamadi. Yukaridaki hata mesajini kontrol edin.
  pause
  exit /b 1
)
