@echo off
cd /d %~dp0
if exist .venv\Scripts\python.exe (
  set "PY=.venv\Scripts\python.exe"
) else if exist ffmpeg_env\Scripts\python.exe (
  set "PY=ffmpeg_env\Scripts\python.exe"
) else if exist ..\ffmpeg_env\Scripts\python.exe (
  set "PY=..\ffmpeg_env\Scripts\python.exe"
) else (
  echo Python environment not found.
  echo Expected ffmpeg_env inside this folder or one level above it.
  pause
  exit /b 1
)
echo Using Python: %PY%
echo Local Content Studio: http://127.0.0.1:8765  (this PC only)
echo Open that address in your browser. Press Ctrl+C to stop.
"%PY%" app.py serve
pause
