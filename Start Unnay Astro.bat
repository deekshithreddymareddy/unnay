@echo off
rem Starts the Unnay Astro website on this computer and opens it in the
rem browser. Close this window to stop the site.
title Unnay Astro
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo The folder .venv is missing. See "Run it" in README.md.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" app.py
echo.
echo The site has stopped.
pause
