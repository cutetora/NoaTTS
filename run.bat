@echo off
cd /d "%~dp0"
REM venv / .venv があればそれを使う。無ければ py -3.12 / python にフォールバック。
REM Voice Studio の生成は読み上げ daemon に頼むので、daemon (トレイ) も起動しておくこと。
if exist "venv\Scripts\python.exe" (
  "venv\Scripts\python.exe" app.py
) else if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" app.py
) else (
  py -3.12 -c "" 2>nul && (py -3.12 app.py) || (python app.py)
)
pause
