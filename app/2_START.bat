@echo off
rem window kabhi achanak band na ho - error dikhta rahe
if "%AK_KEEP%"=="" (
  set AK_KEEP=1
  cmd /k call "%~f0"
  exit /b
)
title AK Song Generator
cd /d "%~dp0"
set NEED=0
if not exist ".venv\Scripts\python.exe" set NEED=1
if not exist "models\READY_v5.txt" set NEED=1
if "%NEED%"=="1" (
  echo Pehli baar setup ho raha hai. Internet on rakho, ye window band mat karna.
  call "%~dp01_INSTALL.bat" auto
  if errorlevel 1 exit /b 1
)
cd /d "%~dp0"
title AK Song Generator
if not exist "models\vae-BF16.gguf" ( echo Models nahi mile. 1_INSTALL.bat dobara chalao. & pause & exit /b 1 )
set GRADIO_ANALYTICS_ENABLED=False
set PATH=%~dp0engine;%PATH%
echo AK Song Generator start ho raha hai... apni alag window khud khulegi (100%% OFFLINE).
echo Ye kaali window band mat karna jab tak music bana rahe ho.
.venv\Scripts\python.exe app.py
if errorlevel 1 ( pause & exit /b 1 )
exit
