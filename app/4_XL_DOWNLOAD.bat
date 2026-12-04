@echo off
title AK Song Generator - XL Model Download
cd /d "%~dp0"
echo ==================================================
echo   XL MODEL (sabse acchi awaaz aur music)
echo   Download: ~5.3 GB  ^|  Graphics card: 12 GB+ VRAM chahiye
echo   Bina graphics card ke XL bahut slow chalega (ek gaana ghanton).
echo ==================================================
echo.
echo Aapke PC ke graphics card:
powershell -NoProfile -Command "Get-CimInstance Win32_VideoController | ForEach-Object { '  - ' + $_.Name }"
echo.
set /p OK=Download karna hai? (Y/N): 
if /i not "%OK%"=="Y" exit /b 0
if not exist models mkdir models
if exist "models\acestep-v15-xl-turbo-Q8_0.gguf" ( echo XL pehle se hai. & pause & exit /b 0 )
echo Download ho raha hai... ruk jaye to ye file dobara chalao, wahin se aage chalega.
curl.exe -L --fail --retry 5 -C - -o "models\acestep-v15-xl-turbo-Q8_0.gguf.part" "https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF/resolve/main/acestep-v15-xl-turbo-Q8_0.gguf" && move /y "models\acestep-v15-xl-turbo-Q8_0.gguf.part" "models\acestep-v15-xl-turbo-Q8_0.gguf" >nul
if not exist "models\acestep-v15-xl-turbo-Q8_0.gguf" ( echo Download fail. Internet check karke dobara chalao. & pause & exit /b 1 )
echo.
echo XL ready! App band karke 2_START.bat se dobara kholo, Quality mein "XL" dikhega.
pause
