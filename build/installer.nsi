; ===================================================================
; PUBG Recoil Pro — NSIS Installer Script
; ===================================================================
; Build with: makensis build/installer.nsi
;
; This is a template for use with electron-builder's NSIS target.
; For a standalone NSIS build (without electron-builder), adjust
; the paths below to point to your build artifacts.
; ===================================================================

!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "LogicLib.nsh"

; -------------------------------------------------------------------
; Metadata
; -------------------------------------------------------------------
Name "PUBG Recoil Pro"
OutFile "PUBGRecoilPro_Setup_v1.0.exe"
InstallDir "$PROGRAMFILES\PUBGRecoilPro"
RequestExecutionLevel admin

!define PRODUCT_NAME "PUBG Recoil Pro"
!define PRODUCT_VERSION "1.0.0"
!define PRODUCT_PUBLISHER "PUBGRecoilPro"
!define PRODUCT_WEB_SITE ""
!define PRODUCT_UNINST_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${PRODUCT_NAME}"

; -------------------------------------------------------------------
; Interface Settings
; -------------------------------------------------------------------
!define MUI_ABORTWARNING
!define MUI_ICON "..\gui\public\icon.ico"
!define MUI_UNICON "..\gui\public\icon.ico"

; -------------------------------------------------------------------
; Pages
; -------------------------------------------------------------------
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "..\LICENSE.txt"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"

; -------------------------------------------------------------------
; Install Section
; -------------------------------------------------------------------
Section "Install"
  SetOutPath "$INSTDIR"

  ; --- Main application files ---
  ; These are built by electron-builder; for standalone NSIS, update paths.
  File /r "..\gui\dist-electron\win-unpacked\*"

  ; --- Firmware files ---
  CreateDirectory "$INSTDIR\firmware"
  SetOutPath "$INSTDIR\firmware"
  File /r "..\firmware\pubg_recoil\*"

  ; --- Backend ---
  CreateDirectory "$INSTDIR\backend"
  SetOutPath "$INSTDIR\backend"
  File "..\backend\dist\pubg_backend.exe"

  ; --- Documentation ---
  CreateDirectory "$INSTDIR\docs"
  SetOutPath "$INSTDIR\docs"
  File "..\README.md"

  ; --- Create shortcuts ---
  CreateDirectory "$SMPROGRAMS\${PRODUCT_NAME}"
  CreateShortCut "$SMPROGRAMS\${PRODUCT_NAME}\${PRODUCT_NAME}.lnk" "$INSTDIR\${PRODUCT_NAME}.exe"
  CreateShortCut "$DESKTOP\${PRODUCT_NAME}.lnk" "$INSTDIR\${PRODUCT_NAME}.exe"
  CreateShortCut "$SMPROGRAMS\${PRODUCT_NAME}\Uninstall.lnk" "$INSTDIR\uninst.exe"

  ; --- Write uninstaller ---
  WriteUninstaller "$INSTDIR\uninst.exe"

  ; --- Registry (Add/Remove Programs) ---
  WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "DisplayName" "${PRODUCT_NAME}"
  WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "UninstallString" "$INSTDIR\uninst.exe"
  WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "DisplayVersion" "${PRODUCT_VERSION}"
  WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "Publisher" "${PRODUCT_PUBLISHER}"
  WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "DisplayIcon" "$INSTDIR\${PRODUCT_NAME}.exe"
  WriteRegDWORD HKLM "${PRODUCT_UNINST_KEY}" "NoModify" 1
  WriteRegDWORD HKLM "${PRODUCT_UNINST_KEY}" "NoRepair" 1

  ; --- Estimate size ---
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  IntFmt $0 "0x%08X" $0
  WriteRegDWORD HKLM "${PRODUCT_UNINST_KEY}" "EstimatedSize" "$0"

  ; --- Optional: Flash Arduino firmware ---
  MessageBox MB_YESNO|MB_ICONQUESTION \
    "Do you want to flash the Arduino firmware now?$\n$\n\
     Make sure your Arduino Pro Micro is connected via USB." \
    IDNO skip_flash

  ; Run avrdude to flash firmware
  ; (avrdude must be bundled or installed)
  IfFileExists "$INSTDIR\firmware\pubg_recoil.hex" 0 skip_flash
  ; nsExec::ExecToLog '"$INSTDIR\tools\avrdude.exe" -C "$INSTDIR\tools\avrdude.conf" -v -patmega32u4 -cavr109 -PCOM3 -b57600 -D -Uflash:w:"$INSTDIR\firmware\pubg_recoil.hex":i'
  DetailPrint "Firmware flash skipped (manual flash required)."
  DetailPrint "Firmware files are in: $INSTDIR\firmware"
  skip_flash:

SectionEnd

; -------------------------------------------------------------------
; Uninstall Section
; -------------------------------------------------------------------
Section "Uninstall"
  ; Remove shortcuts
  Delete "$SMPROGRAMS\${PRODUCT_NAME}\${PRODUCT_NAME}.lnk"
  Delete "$SMPROGRAMS\${PRODUCT_NAME}\Uninstall.lnk"
  RMDir "$SMPROGRAMS\${PRODUCT_NAME}"
  Delete "$DESKTOP\${PRODUCT_NAME}.lnk"

  ; Remove application files
  RMDir /r "$INSTDIR"

  ; Remove registry keys
  DeleteRegKey HKLM "${PRODUCT_UNINST_KEY}"

SectionEnd
