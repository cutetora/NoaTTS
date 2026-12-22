@echo off
cd /d "%~dp0"
REM venv (setup.bat が作る) / .venv (scripts\setup_dev_env.ps1 が作る) があればそれを使う。
REM 無ければ py -3.12 / pythonw にフォールバック (Irodori-TTS v5 は Python 3.12 以上が要る)。
REM 引数 (%*) はそのまま tray.py へ渡す (例: --welcome で初回ウェルカム起動)。
if exist "venv\Scripts\pythonw.exe" (
  start "" "venv\Scripts\pythonw.exe" tray.py %*
) else if exist ".venv\Scripts\pythonw.exe" (
  start "" ".venv\Scripts\pythonw.exe" tray.py %*
) else (
  py -3.12 -c "" 2>nul && (start "" pyw -3.12 tray.py %*) || (start "" pythonw tray.py %*)
)
REM call 元(setup.bat 等)を巻き込まないよう exit /b を使う。
exit /b
