@echo off
rem ============================================================
rem DfoVibrationJP (90JP / ARAD.exe) build script  [ASCII only!]
rem   Refactored from the 90US baseline: same architecture, JP addresses.
rem   1) DfoVibrationJP.dll   x86 32-bit, -nostdlib (KERNEL32 single dep)
rem   2) VibLoader_90JP.exe   x86 32-bit injector (admin manifest)
rem output -> release\
rem NOTE: keep this file ASCII-only -- CJK bytes break cmd parsing.
rem ============================================================
setlocal

rem ---- toolchain: auto-detect the WinGet LLVM-MinGW version directory ----
rem The package upgrades in place, so a hard-coded llvm-mingw-YYYYMMDD will
rem break. Pick the newest llvm-mingw-*-ucrt-x86_64 that has gcc.exe.
set WINPKG=<USERPROFILE>\AppData\Local\Microsoft\WinGet\Packages\MartinStorsjo.LLVM-MinGW.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe
set TOOL=
for /d %%D in ("%WINPKG%\llvm-mingw-*-ucrt-x86_64") do if exist "%%D\bin\gcc.exe" set TOOL=%%D\bin
if "%TOOL%"=="" (
  echo [ERR] LLVM-MinGW not found under %WINPKG%
  echo       set TOOL=^<path-to-llvm-mingw^>\bin manually
  exit /b 1
)
echo Using toolchain: %TOOL%
set ROOT=%~dp0
set OUT=%ROOT%release

if not exist "%OUT%" mkdir "%OUT%"

echo [1/3] Building DfoVibrationJP.dll (x86, C, no CRT) ...
"%TOOL%\gcc.exe" -m32 -O2 -Wall -Wextra -Wno-unused-parameter ^
    -nostdlib -Wl,--entry=_DllMain@12 -o "%OUT%\DfoVibrationJP.dll" ^
    "%ROOT%dfovib.c" "%ROOT%hooks.c" "%ROOT%hooks_asm.s" ^
    -shared -luser32 -lkernel32 || goto :fail

echo [2/3] Embedding UAC manifest ...
"%TOOL%\windres.exe" -F pe-i386 -i "%ROOT%loader_jp.rc" -o "%OUT%\loader_jp_res.o" || goto :fail

echo [3/3] Building VibLoader_90JP.exe (x86 injector, admin) ...
"%TOOL%\gcc.exe" -m32 -O2 -Wall -Wextra -Wno-unused-parameter ^
    -o "%OUT%\VibLoader_90JP.exe" "%ROOT%loader_jp.c" "%OUT%\loader_jp_res.o" ^
    -static -static-libgcc -luser32 -lkernel32 || goto :fail

echo.
echo ============ BUILD OK ============
echo   %OUT%\DfoVibrationJP.dll
echo   %OUT%\VibLoader_90JP.exe   (admin: double-click triggers UAC)
exit /b 0

:fail
echo.
echo BUILD FAILED.
exit /b 1
