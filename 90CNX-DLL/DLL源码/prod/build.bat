@echo off
rem ============================================================
rem 90CNX 生产版 build (LLVM-MinGW x86)
rem output:  ..\release\DfoVibration.dll   (宿主只认此模块名)
rem 源码:    prod\ dfovib_90x.c hooks_90x.c hooks_90x.S
rem          ..\common\ vib_90x_addrs.h vib_protocol.h
rem 说明:    Loader exe 复用 90CN 的 DfoVibration_90CNX_Loader.exe
rem          (DLL_NAME=DfoVibration.dll, 与本 DLL 同名, 无需重编)
rem cache:   重定向到 ..\..\work\cache (不污染 C 盘)
rem ============================================================
setlocal
set TOOL=C:/Users/12290/AppData/Local/Microsoft/WinGet/Packages/MartinStorsjo.LLVM-MinGW.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe/llvm-mingw-20260908-ucrt-x86_64/bin
set ROOT=%~dp0
set OUT=%ROOT%..\release
set CACHE=%ROOT%..\..\work\cache
if not exist "%OUT%" mkdir "%OUT%"
if not exist "%CACHE%" mkdir "%CACHE%"

for %%I in ("%CACHE%") do set CACHE_S=%%~sI
if "%CACHE_S%"=="" set CACHE_S=%CACHE%
set TMP=%CACHE_S%
set TEMP=%CACHE_S%

echo [1/1] Building DfoVibration.dll (x86, 90CNX production) ...
"%TOOL%\gcc.exe" -m32 -O2 -Wall -Wextra -fms-extensions -DVIB_PROFILE_90CNX ^
  -I"%ROOT%..\common" ^
  -o "%OUT%\DfoVibration.dll" ^
  "%ROOT%dfovib_90x.c" "%ROOT%hooks_90x.c" "%ROOT%hooks_90x.S" ^
  -shared -static-libgcc
if errorlevel 1 goto :fail

echo.
echo ============ BUILD OK ============
echo output: %OUT%\DfoVibration.dll
exit /b 0

:fail
echo.
echo BUILD FAILED.
exit /b 1
