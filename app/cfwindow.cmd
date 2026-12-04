@echo off
rem CineForge ko apni alag window mein kholta hai (browser tab nahi). Args: url.dll,FileProtocolHandler URL
setlocal
:findurl
if "%~1"=="" goto gotit
set "A=%~1"
if /i "%A:~0,4%"=="http" set "U=%~1"
shift
goto findurl
:gotit
if "%U%"=="" exit /b 1
> "%TEMP%\cineforge_url.txt" echo %U%
set "E=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if not exist "%E%" set "E=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
if not exist "%E%" set "E=%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"
if not exist "%E%" goto nobrowser
start "" /wait "%E%" --app=%U% --user-data-dir="%LOCALAPPDATA%\AK Media\CineForge\window" --no-first-run --no-default-browser-check --disable-sync --disable-extensions --disable-background-networking --disable-component-update --disable-features=Translate,msEdgeTranslate --disable-translate --proxy-server=127.0.0.1:9 --window-size=1400,900
taskkill /f /im CineForge.exe >nul 2>&1
goto :eof
:nobrowser
rundll32 url.dll,FileProtocolHandler %U%
