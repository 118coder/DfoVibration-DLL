@echo off
rem ============================================================
rem Deploy S4A21 R2 to the client, using the S4 naming rule:
rem   S4 -> DfoVibration.dll  (host auto_inject scans THIS name only)
rem   S1 -> DfoVibration_OLD.dll
rem Never name it DfoVibration.dll.dll, and never rely on the
rem build-time name (DfoVibrationS4A21.dll) for host injection.
rem ASCII only: Chinese text breaks cmd parsing.
rem ============================================================
setlocal
set SRC=%~dp0release_r2
set DST=E:\Game\S4A21_CN
set STAMP=%DATE:~0,4%%DATE:~5,2%%DATE:~8,2%_%TIME:~0,2%%TIME:~3,2%
set STAMP=%STAMP: =0%

if not exist "%SRC%\DfoVibrationS4A21.dll" (
    echo [FAIL] build first: py -3 build_r2.py
    exit /b 1
)
if not exist "%DST%\DNF.exe" (
    echo [FAIL] client dir not found: %DST%
    exit /b 1
)

tasklist /FI "IMAGENAME eq DNF.exe" | find /I "DNF.exe" >nul
if not errorlevel 1 (
    echo [WARN] DNF.exe is running. Close the game first, or the DLL stays locked.
    exit /b 1
)

if exist "%DST%\DfoVibration.dll" (
    copy /Y "%DST%\DfoVibration.dll" "%DST%\DfoVibration.dll.bak_%STAMP%" >nul
)
if exist "%DST%\DfoVibration.ini" (
    copy /Y "%DST%\DfoVibration.ini" "%DST%\DfoVibration.ini.bak_%STAMP%" >nul
)

copy /Y "%SRC%\DfoVibrationS4A21.dll" "%DST%\DfoVibration.dll" || goto :fail
if exist "%SRC%\DfoVibrationS4A21.ini" (
    copy /Y "%SRC%\DfoVibrationS4A21.ini" "%DST%\DfoVibration.ini" || goto :fail
    copy /Y "%SRC%\DfoVibrationS4A21.ini" "%DST%\DfoVibrationS4A21.ini" || goto :fail
)

echo ============ DEPLOYED ============
echo   %DST%\DfoVibration.dll
echo   ini: %DST%\DfoVibration.ini
echo   log: %DST%\DfoVibration.log
exit /b 0

:fail
echo [FAIL] copy failed
exit /b 1
