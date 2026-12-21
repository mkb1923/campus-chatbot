@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
if not exist "requirements.txt" goto fail
if exist ".venv\Scripts\python.exe" goto deps
for %%V in (3.13 3.12 3.11) do (
  py -%%V -c "import sys" >nul 2>&1
  if not errorlevel 1 (
    py -%%V -m venv .venv
    if errorlevel 1 goto fail
    goto deps
  )
)
python -c "import sys;sys.exit(not ((3,11) <= sys.version_info[:2] <= (3,13)))" >nul 2>&1
if errorlevel 1 goto missing
python -m venv .venv
if errorlevel 1 goto fail
:deps
".venv\Scripts\python.exe" -c "import sys;sys.exit(not ((3,11) <= sys.version_info[:2] <= (3,13)))"
if errorlevel 1 goto missing
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -c "import flask, pypdf, defusedxml; from src.uskudar import CAT; print(len(CAT),'konu hazir')"
if errorlevel 1 goto fail
echo Campus V8 - MiniLM CPU kuruluyor. Ilk indirme yaklasik 130 MiB.
".venv\Scripts\python.exe" -m pip install -r requirements-semantic.txt
if errorlevel 1 goto fallback
".venv\Scripts\python.exe" install_model.py
if errorlevel 1 goto fallback
goto complete
:fallback
echo UYARI: Model yuklenemedi. Sozcuk aramasi aktif. Interneti kontrol edip Kurulum.cmd tekrar calistirin.
:complete
echo Kurulum tamam. Baslat.cmd dosyasini acin.
pause
exit /b 0
:missing
echo Python 3.11, 3.12 veya 3.13 gerekli. Ornek: py install 3.13
:fail
echo Kurulum tamamlanamadi. ZIP dosyasini tamamen cikardiginizi kontrol edin.
pause
exit /b 1
