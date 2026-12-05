@echo off
rem ============================================================
rem DFO OLD vibration plugin - Citris60 profile installer
rem usage: install_citris60.bat [citris60_client_dir]
rem Copies the Citris60-profile DLL into the client dir UNDER THE NAME
rem DfoVibration_OLD.dll, so the existing host auto_inject (which
rem looks for DfoVibration_OLD.dll) needs NO change.
rem Default client dir: <GAME_DIR>
rem NOTE: this does NOT touch the unrelated third-party dinput8.dll
rem already present in the client dir (input dump proxy, no conflict).
rem Keep this file ASCII-only (cmd decodes as GBK).
rem ============================================================
setlocal
set GAME=%~1
if "%GAME%"=="" set GAME=<GAME_DIR>

if not exist "%GAME%\DNF.exe" (
    echo ERROR: no DNF.exe at "%GAME%"
    exit /b 1
)

rem Back up any existing vibration dll before overwrite (never destroy a running build)
if exist "%GAME%\DfoVibration_OLD.dll" (
    copy /y "%GAME%\DfoVibration_OLD.dll" "%GAME%\DfoVibration_OLD.dll.citrisbak" >nul
)

copy /y "%~dp0release\DfoVibration_Citris60.dll" "%GAME%\DfoVibration_OLD.dll" >nul
if errorlevel 1 goto :fail

echo ============================================
echo Installed Citris60 profile:
rem   %GAME%\DfoVibration_OLD.dll   (Citris60 build)
echo Log: DfoVibration_OLD_dll.log next to the dll
echo   Expect: "[hook] target=Citris60 anchors=13"
echo           idx=1 OK 0x0054BDA0 / idx=8 OK 0x004A5770
echo           idx=9 OK 0x0042C9DE / idx=12 OK 0x00548E20
echo           idx=0 UNRESOLVED in Citris60 - skip (sender not located)
echo           hooks installed: 4/13 (Citris60)
echo   "sig mismatch - REFUSE" = protection working, NOT a failure.
echo ============================================
exit /b 0

:fail
echo INSTALL FAILED
exit /b 1
