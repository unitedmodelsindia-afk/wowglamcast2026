Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!define APPNAME "AK Song Generator"
!define VER "15"
Name "${APPNAME}"
Caption "Setup - AKSG v${VER} (AK MEDIA)"
OutFile "AK_Song_Generator_Setup_v${VER}.exe"
InstallDir "D:\AK Song Generator"
RequestExecutionLevel user
SetCompressor /SOLID lzma
BrandingText "AK MEDIA"
!define MUI_ICON "app\app.ico"
!define MUI_UNICON "app\app.ico"
!define MUI_WELCOMEPAGE_TITLE "AK Song Generator v${VER} - 100% OFFLINE"
!define MUI_WELCOMEPAGE_TEXT "Naya v15: app ab chalte waqt internet bilkul nahi chhoota. Offline tala laga hai - fonts, awaazein, Voice Clone, Stems sab PC ke andar se.$\r$\n$\r$\nPEHLE SE INSTALL HAI? Agle page par wahi purana folder chuno (jahan 2_START.bat hai) - models (~8 GB) dobara download nahi honge, aapke gaane safe rahenge.$\r$\n$\r$\nApp khula ho to setup use band kar dega."
!define MUI_DIRECTORYPAGE_TEXT_TOP "Purana AK Song Generator / AK Music Studio folder mila to wahi chuna gaya hai. Naya install ho to D: drive better hai (14 GB jagah chahiye)."
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "AK Song Generator abhi kholo"
!define MUI_FINISHPAGE_RUN_FUNCTION RunApp
!define MUI_FINISHPAGE_SHOWREADME "$INSTDIR\README.txt"
!define MUI_FINISHPAGE_SHOWREADME_TEXT "README (naya kya hai) padho"
!define MUI_FINISHPAGE_SHOWREADME_NOTCHECKED
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

!macro TRYDIR D
  ${If} $0 == ""
    IfFileExists "${D}\2_START.bat" 0 +2
      StrCpy $0 "${D}"
  ${EndIf}
!macroend

Function .onInit
  StrCpy $0 ""
  ReadRegStr $1 HKCU "Software\AK Media\AK Song Generator" "InstallDir"
  ${If} $1 != ""
    IfFileExists "$1\2_START.bat" 0 +2
      StrCpy $0 $1
  ${EndIf}
  ${If} $0 == ""
    ReadRegStr $1 HKCU "Software\AK Media\AK Music Studio" "InstallDir"
    ${If} $1 != ""
      IfFileExists "$1\2_START.bat" 0 +2
        StrCpy $0 $1
    ${EndIf}
  ${EndIf}
  !insertmacro TRYDIR "D:\AK Song Generator"
  !insertmacro TRYDIR "D:\AK_Song_Generator"
  !insertmacro TRYDIR "D:\AK_Music_Studio"
  !insertmacro TRYDIR "D:\AK Music Studio"
  !insertmacro TRYDIR "C:\AK Song Generator"
  !insertmacro TRYDIR "C:\AK_Music_Studio"
  !insertmacro TRYDIR "$PROFILE\AK Song Generator"
  !insertmacro TRYDIR "$PROFILE\AK Music Studio"
  !insertmacro TRYDIR "$DESKTOP\AK Song Generator"
  !insertmacro TRYDIR "$DESKTOP\AK Music Studio"
  !insertmacro TRYDIR "C:\AKMedia\MusicStudio"
  ${If} $0 != ""
    StrCpy $INSTDIR $0
  ${Else}
    IfFileExists "D:\*.*" +2 0
      StrCpy $INSTDIR "$PROFILE\AK Song Generator"
  ${EndIf}
FunctionEnd

Function RunApp
  Exec '"$SYSDIR\cmd.exe" /c start "" "$INSTDIR\2_START.bat"'
FunctionEnd

Section "Install"
  DetailPrint "Chalta hua app band kar rahe hain (agar khula ho)..."
  nsExec::Exec 'taskkill /f /t /fi "IMAGENAME eq cmd.exe" /fi "WINDOWTITLE eq AK Song Generator*"'
  nsExec::Exec 'taskkill /f /t /fi "IMAGENAME eq cmd.exe" /fi "WINDOWTITLE eq My Music Studio*"'
  nsExec::Exec 'powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-Process | Where-Object { $$_.Path -like $\'$INSTDIR\*$\' } | Stop-Process -Force -ErrorAction SilentlyContinue"'
  Sleep 1500
  SetOutPath "$INSTDIR"
  RMDir /r "$INSTDIR\__pycache__"
  File /r "app\*"
  CreateShortcut "$DESKTOP\AK Song Generator.lnk" "$INSTDIR\2_START.bat" "" "$INSTDIR\app.ico"
  Delete "$DESKTOP\AK Music Studio.lnk"
  CreateDirectory "$SMPROGRAMS\AK Song Generator"
  CreateShortcut "$SMPROGRAMS\AK Song Generator\AK Song Generator.lnk" "$INSTDIR\2_START.bat" "" "$INSTDIR\app.ico"
  CreateShortcut "$SMPROGRAMS\AK Song Generator\Uninstall.lnk" "$INSTDIR\Uninstall_AK_Song_Generator.exe"
  WriteUninstaller "$INSTDIR\Uninstall_AK_Song_Generator.exe"
  WriteRegStr HKCU "Software\AK Media\AK Song Generator" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "Software\AK Media\AK Song Generator" "Version" "${VER}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AKSongGenerator" "DisplayName" "AK Song Generator"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AKSongGenerator" "DisplayVersion" "${VER}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AKSongGenerator" "Publisher" "AK MEDIA"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AKSongGenerator" "DisplayIcon" "$INSTDIR\app.ico"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AKSongGenerator" "UninstallString" '"$INSTDIR\Uninstall_AK_Song_Generator.exe"'
  IfFileExists "$INSTDIR\models\READY_v5.txt" +2 0
    DetailPrint "Pehli baar: app kholte hi models download honge (~8 GB, internet chahiye). Uske baad hamesha offline."
SectionEnd

Section "Uninstall"
  Delete "$DESKTOP\AK Song Generator.lnk"
  RMDir /r "$SMPROGRAMS\AK Song Generator"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AKSongGenerator"
  MessageBox MB_YESNO|MB_DEFBUTTON2 "Kya models (~8 GB) aur aapke gaane bhi delete karne hain?$\r$\nNo dabaoge to sirf shortcut hatega, folder safe rahega." IDYES delall
  Goto done
  delall:
  DeleteRegKey HKCU "Software\AK Media\AK Song Generator"
  RMDir /r "$INSTDIR"
  done:
SectionEnd
