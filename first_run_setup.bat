@echo off
REM ============================================================
REM  NoaTTS first-run setup (for THIN portable build)
REM  Downloads heavy libraries (torch/CUDA, ~4GB) one time only.
REM  CUDA build is auto-selected to match your GPU.
REM  Called automatically by the launcher when torch is missing.
REM  Lives in scripts\ ; cd to the app root (parent) so python\ resolves.
REM
REM  NOTE: no multi-line ( ) blocks on purpose. Parenthesized if-blocks
REM  with blank echos were misparsed by cmd ("." was unexpected). We use
REM  single-line `if errorlevel 1 goto :fail` instead, which is robust.
REM ============================================================
setlocal
chcp 65001 >nul
cd /d "%~dp0"
REM if launched from scripts\, step up to the app root (where python\ is).
if not exist "python\python.exe" if exist "..\python\python.exe" cd ..
set "PPY=python\python.exe"

echo.
echo === NoaTTS first-run setup ===
echo  Downloading required libraries (~4GB) and the TTS model (~4.5GB). First run only.
echo.

REM --- 0) sanity: bundled python must exist ---
if not exist "%PPY%" goto :no_python

"%PPY%" -m pip install --upgrade pip

REM --- 1) detect GPU / CUDA (cu128 / cu126; "old" = driver too old, "none" = no GPU) ---
set "CUDA_TAG="
for /f "delims=" %%i in ('"%PPY%" detect_cuda.py 2^>nul') do set "CUDA_TAG=%%i"
if "%CUDA_TAG%"=="" set "CUDA_TAG=none"
if /I "%CUDA_TAG%"=="none" goto :no_gpu
if /I "%CUDA_TAG%"=="old" goto :old_driver
goto :install_deps

:no_gpu
echo.
echo [WARN] No NVIDIA GPU / driver detected by nvidia-smi.
echo        NoaTTS needs an NVIDIA GPU (VRAM 6GB or more) with an up-to-date driver.
echo        Continuing with the CUDA 12.8 build, but it may not run.
echo        Install the latest NVIDIA driver and re-run this if it fails.
echo.
set "CUDA_TAG=cu128"
goto :install_deps

:old_driver
echo.
echo [WARN] Your NVIDIA driver is too old (CUDA 12.6 or newer is required).
echo        Continuing, but NoaTTS will not use the GPU until you update the driver:
echo        https://www.nvidia.com/Download/index.aspx
echo.
set "CUDA_TAG=cu126"

:install_deps
REM --- 2) torch (CUDA-matched) + the rest, with torch pinned (install_deps.py) ---
echo [1/2] Installing torch (CUDA=%CUDA_TAG%) and dependencies ...
"%PPY%" install_deps.py %CUDA_TAG%
if errorlevel 1 goto :deps_fail

REM --- 3) pre-download the default TTS model (Irodori-TTS v5 MF) ---
REM     Done now so the FIRST launch is instant. Non-fatal: if it fails,
REM     the app re-fetches the model on first launch.
echo [2/2] Downloading the TTS model (Irodori-TTS v5, about 4.5GB) ...
"%PPY%" download_models.py
if errorlevel 1 echo [WARN] Model pre-download did not finish (will retry on first launch).

echo.
echo === Setup complete. Launching NoaTTS... ===
endlocal
exit /b 0

:no_python
echo [ERROR] Bundled Python not found: %PPY%
echo         The folder looks broken. Re-extract the ZIP and try again.
goto :fail

:deps_fail
echo.
echo [ERROR] Failed to install dependencies.
echo   Likely causes:
echo     - 'git' is not installed (some engines are pulled from GitHub)
echo       install Git for Windows: https://git-scm.com/download/win
echo     - Internet connection dropped mid-download / download.pytorch.org unreachable
echo   Fix the above, then run NoaTTS again.
goto :fail

:fail
echo.
echo Setup did not finish. NoaTTS will not start yet.
echo Re-run NoaTTS after fixing the issue above.
echo.
pause
endlocal
exit /b 1
