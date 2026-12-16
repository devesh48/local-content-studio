@echo off
setlocal
cd /d %~dp0
echo ============================================================
echo  Local Content Studio - one-time install
echo  This installs Python 3.12 + FFmpeg if missing, creates the
echo  ffmpeg_env environment in this folder, and installs Pillow.
echo  Nothing is exposed to your network; the tool runs only on
echo  this PC at http://127.0.0.1:8765
echo ============================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo Python not found. Installing Python 3.12 via winget...
  winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements
  echo.
  echo Python was just installed. Close this window, reopen install.bat,
  echo and it will continue. ^(Windows needs a fresh window for PATH.^)
  pause
  exit /b 0
)

where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo FFmpeg not found. Installing FFmpeg via winget...
  winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
  echo.
  echo FFmpeg was just installed. Close this window, reopen install.bat,
  echo and it will continue. ^(Windows needs a fresh window for PATH.^)
  pause
  exit /b 0
)

echo Python found:
python --version
echo FFmpeg found:
ffmpeg -version | findstr /b "ffmpeg version"
echo.

if not exist ffmpeg_env\Scripts\python.exe (
  echo Creating environment ffmpeg_env in this folder...
  python -m venv ffmpeg_env
  if errorlevel 1 (
    echo ERROR: could not create ffmpeg_env. See the message above.
    pause
    exit /b 1
  )
) else (
  echo Environment ffmpeg_env already exists - reusing it.
)

echo Installing requirements ^(Pillow only^)...
ffmpeg_env\Scripts\python.exe -m pip install --upgrade pip
ffmpeg_env\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
  echo ERROR: pip install failed. Check your internet connection and retry.
  pause
  exit /b 1
)

echo.
echo ============================================================
echo  Install complete.
echo  From now on, just double-click start.bat in this folder,
echo  then open http://127.0.0.1:8765 in your browser.
echo ============================================================
echo.
set /p LAUNCH=Start Local Content Studio now? [Y/N]
if /i "%LAUNCH%"=="Y" (
  call start.bat
)
endlocal
