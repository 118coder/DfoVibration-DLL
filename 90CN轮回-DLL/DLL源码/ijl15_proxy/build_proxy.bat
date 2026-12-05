@echo off
rem ============================================================
rem ijl15 proxy (vib plugin host) build - LLVM-MinGW x86
rem output: DLL源码\release\ijl15.dll
rem temp/cache redirected to work\cache (keep C: clean)
rem ============================================================
setlocal
set TOOL=<USERPROFILE>\AppData\Local\Microsoft\WinGet\Packages\MartinStorsjo.LLVM-MinGW.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe\llvm-mingw-20260602-ucrt-x86_64\bin
set ROOT=%~dp0
set OUT=%ROOT%..\release
set CACHE=%ROOT%..\..\work\cache
if not exist "%OUT%" mkdir "%OUT%"
if not exist "%CACHE%" mkdir "%CACHE%"

for %%I in ("%CACHE%") do set CACHE_S=%%~sI
if "%CACHE_S%"=="" set CACHE_S=%CACHE%
set TMP=%CACHE_S%
set TEMP=%CACHE_S%

echo [1/1] Building ijl15.dll (x86 proxy, vib-pluginhost-1, no-CRT kernel32-only) ...
"%TOOL%\gcc.exe" -m32 -O2 -Wall -Wextra -fno-builtin -nostdlib -o "%OUT%\ijl15.dll" "%ROOT%proxy.c" "%ROOT%proxy_thunks.s" "%ROOT%ijl15.def" -shared -Wl,-e,_dll_startup@12 -lkernel32
if errorlevel 1 goto :fail

echo.
echo ============ BUILD OK ============
echo output: %OUT%\ijl15.dll
exit /b 0

:fail
echo.
echo BUILD FAILED.
exit /b 1
