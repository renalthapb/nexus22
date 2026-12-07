@echo off
cd /d "%~dp0"
where uv >nul 2>&1
if errorlevel 1 (
  echo uv tidak ditemukan. Instal uv terlebih dahulu: https://docs.astral.sh/uv/getting-started/installation/
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  uv venv || exit /b 1
)
uv pip install --python ".venv\Scripts\python.exe" -r requirements.txt || exit /b 1
echo Server bind: 0.0.0.0:9000
echo Akses lokal: http://127.0.0.1:9000
echo Akses dari perangkat lain: http://IP-KOMPUTER:9000
echo Tekan Ctrl+C untuk menghentikan server.
".venv\Scripts\python.exe" app.py --host 0.0.0.0 --port 9000
pause
