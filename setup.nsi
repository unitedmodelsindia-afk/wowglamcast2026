Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!define APPNAME "CineForge"
!define VER "2"
Name "${APPNAME}"
Caption "Setup - CineForge v${VER} OFFLINE (AK MEDIA)"
OutFile "CineForge_Offline_Setup_v${VER}.exe"
InstallDir "D:\CineForge"
RequestExecutionLevel user
SetCompressor /SOLID lzma
BrandingText "AK MEDIA"
!define MUI_WELCOMEPAGE_TITLE "CineForge v${VER} - 100% OFFLINE"
!define MUI_WELCOMEPAGE_TEXT "Is version mein ffmpeg pehle se andar hai - pehli baar bhi koi download nahi, internet band karke bhi chalega.$\r$\n$\r$\nApp ab browser tab mein nahi, apni alag window mein khulta hai. Window band karo to app band.$\r$\n$\r$\nApp khula ho to setup use band kar dega."
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "CineForge abhi kholo"
!define MUI_FINISHPAGE_RUN_FUNCTION RunApp
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function .onInit
  ReadRegStr $1 HKCU "Software\AK Media\CineForge" "InstallDir"
  ${If} $1 != ""
    StrCpy $INSTDIR $1
  ${Else}
    IfFileExists "D:\*.*" +2 0
      StrCpy $INSTDIR "$PROFILE\CineForge"
  ${EndIf}
FunctionEnd

Function RunApp
  Exec '"$SYSDIR\cmd.exe" /c start "" /min "$INSTDIR\START_CineForge.cmd"'
FunctionEnd

Section "Install"
  nsExec::Exec 'taskkill /f /im CineForge.exe'
  Sleep 800
  SetOutPath "$INSTDIR"
  File /r "app\*"
  CreateShortcut "$DESKTOP\CineForge.lnk" "$INSTDIR\START_CineForge.cmd" "" "$INSTDIR\CineForge.exe" 0 SW_SHOWMINIMIZED
  CreateDirectory "$SMPROGRAMS\CineForge"
  CreateShortcut "$SMPROGRAMS\CineForge\CineForge.lnk" "$INSTDIR\START_CineForge.cmd" "" "$INSTDIR\CineForge.exe" 0 SW_SHOWMINIMIZED
  CreateShortcut "$SMPROGRAMS\CineForge\Uninstall.lnk" "$INSTDIR\Uninstall_CineForge.exe"
  WriteUninstaller "$INSTDIR\Uninstall_CineForge.exe"
  WriteRegStr HKCU "Software\AK Media\CineForge" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CineForge" "DisplayName" "CineForge (AK Media)"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CineForge" "DisplayVersion" "${VER}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CineForge" "Publisher" "AK MEDIA"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CineForge" "UninstallString" '"$INSTDIR\Uninstall_CineForge.exe"'
SectionEnd

Section "Uninstall"
  nsExec::Exec 'taskkill /f /im CineForge.exe'
  Delete "$DESKTOP\CineForge.lnk"
  RMDir /r "$SMPROGRAMS\CineForge"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CineForge"
  DeleteRegKey HKCU "Software\AK Media\CineForge"
  Delete "$INSTDIR\CineForge.exe"
  Delete "$INSTDIR\cfwindow.cmd"
  Delete "$INSTDIR\START_CineForge.cmd"
  Delete "$INSTDIR\README.txt"
  RMDir /r "$INSTDIR\ffmpeg"
  Delete "$INSTDIR\Uninstall_CineForge.exe"
SectionEnd
