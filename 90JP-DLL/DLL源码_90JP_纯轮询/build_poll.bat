@echo off
rem ============================================================
rem DfoVibrationJP (90JP) PURE-POLL build script  [ASCII only]
rem   x86 32-bit DLL, no hooks, KERNEL32-only, -nostdlib
rem Usage: build_poll.bat [full-path-to-i686-w64-mingw32-gcc.exe]
rem        (omit to use i686-w64-mingw32-gcc.exe from PATH)
rem ============================================================
setlocal
set GCC=%~1
if "%GCC%"=="" set GCC=i686-w64-mingw32-gcc.exe
set ROOT=%~dp0
set OUT=%ROOT%release
if not exist "%OUT%" mkdir "%OUT%"
echo Using compiler: %GCC%
"%GCC%" -m32 -O2 -ffreestanding -fno-builtin ^
    -Wall -Wextra -Wno-unused-parameter -nostdlib ^
    -Wl,--entry=_DllMain@12 -o "%OUT%\DfoVibrationJP.dll" ^
    "%ROOT%dfovibjp_poll.c" -I"%ROOT%." -shared -luser32 -lkernel32
if errorlevel 1 goto fail
echo BUILD OK: %OUT%\DfoVibrationJP.dll
exit /b 0
:fail
echo BUILD FAILED.
exit /b 1
