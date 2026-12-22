@echo off
rem ============================================================
rem DfoVibrationJP (90JP) v3.0.0-hook-stable build script
rem   x86 32-bit DLL, -nostdlib, KERNEL32-only.
rem Usage: build_hook_stable.bat [full-path-to-i686-w64-mingw32-gcc.exe]
rem ============================================================
setlocal
set GCC=%~1
if "%GCC%"=="" set GCC=i686-w64-mingw32-gcc.exe
set ROOT=%~dp0
set OUT=%ROOT%release
if not exist "%OUT%" mkdir "%OUT%"
echo Using compiler: %GCC%
"%GCC%" -m32 -O2 -ffreestanding -fno-builtin -fno-stack-protector ^
    -Wall -Wextra -Wno-unused-parameter -nostdlib ^
    -Wl,--entry=_DllMain@12 -o "%OUT%\DfoVibrationJP.dll" ^
    "%ROOT%dfovib.c" "%ROOT%hooks.c" "%ROOT%hooks_asm.s" ^
    -I"%ROOT%." -shared -luser32 -lkernel32
if errorlevel 1 goto fail
echo BUILD OK: %OUT%\DfoVibrationJP.dll
exit /b 0
:fail
echo BUILD FAILED.
exit /b 1
