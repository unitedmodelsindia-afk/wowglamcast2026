@echo off
cd /d "%~dp0"
set "TARGET=%~dp02_START.bat"
set "WD=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$d=[Environment]::GetFolderPath('Desktop'); $s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d 'AK Song Generator.lnk')); $s.TargetPath=$env:TARGET; $s.WorkingDirectory=$env:WD; $i=Join-Path $env:WD 'app.ico'; if(Test-Path $i){$s.IconLocation=$i}else{$s.IconLocation=(Join-Path $env:SystemRoot 'System32\imageres.dll')+',103'}; $s.Description='AK Song Generator'; $s.Save()"
if errorlevel 1 ( echo Shortcut nahi bana. Is file ko right-click karke "Run as administrator" try karo. & pause & exit /b 1 )
echo Desktop par "AK Song Generator" shortcut ban gaya!
if /i not "%~1"=="auto" pause
exit /b 0
