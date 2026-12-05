@echo off
rem ============================================================
rem DFO S1A12 vibration plugin - bytecode-located profile build (32-bit DLL)
rem Target: E:/DOF LX\DfoVibration_OLD_S1A12\DNF.exe
rem Toolchain: existing LLVM-MinGW i686 (no new download)
rem Output: release\DfoVibration_S1A12.dll
rem NOTE: keep this file ASCII-only (cmd decodes as GBK).
rem ============================================================
setlocal
cd /d "%~dp0"
set GCC=
if exist "C:/Users/12290/AppData/Local/Microsoft/WinGet/Packages/MartinStorsjo.LLVM-MinGW.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe/llvm-mingw-20260908-ucrt-x86_64/bin/i686-w64-mingw32-gcc.exe" set GCC=C:/Users/12290/AppData/Local/Microsoft/WinGet/Packages/MartinStorsjo.LLVM-MinGW.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe/llvm-mingw-20260908-ucrt-x86_64/bin/i686-w64-mingw32-gcc.exe
if not defined GCC if exist "C:/mingw64/mingw64/bin/i686-w64-mingw32-gcc.exe" set GCC=C:/mingw64/mingw64/bin/i686-w64-mingw32-gcc.exe
if not defined GCC (
    echo ERROR: 32-bit gcc not found
    exit /b 1
)
echo Using: %GCC%
if not exist "release" mkdir "release"
set DEFS=-DVIB_TARGET=90 -DWINVER=0x0501 -D_WIN32_WINNT=0x0501
"%GCC%" -c -O2 hooks_old_asm.s -o build_s1a12_asm.o
if errorlevel 1 goto :fail
"%GCC%" -c -O2 -m32 %DEFS% dfovib_old.c -o build_s1a12_dll.o
if errorlevel 1 goto :fail
"%GCC%" -c -O2 -m32 %DEFS% hooks_old.c -o build_s1a12_hooks.o
if errorlevel 1 goto :fail
"%GCC%" -c -O2 -m32 %DEFS% common\ini_util.c -o build_s1a12_ini.o
if errorlevel 1 goto :fail
"%GCC%" -m32 -shared -static -o "release\DfoVibration_S1A12.dll" build_s1a12_dll.o build_s1a12_hooks.o build_s1a12_ini.o build_s1a12_asm.o -static-libgcc
if errorlevel 1 goto :fail
del /q build_s1a12_*.o 2>nul
echo Built: release\DfoVibration_S1A12.dll
exit /b 0
:fail
echo BUILD FAILED
exit /b 1
