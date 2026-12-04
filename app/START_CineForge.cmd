@echo off
cd /d "%~dp0"
set "PATH=%~dp0;%PATH%"
set "HTTP_PROXY=http://127.0.0.1:9"
set "HTTPS_PROXY=http://127.0.0.1:9"
set "NO_PROXY=127.0.0.1,localhost"
taskkill /f /im CineForge.exe >nul 2>&1
start "CineForge" /min "%~dp0CineForge.exe"
