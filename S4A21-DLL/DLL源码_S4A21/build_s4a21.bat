@echo off
rem ============================================================
rem DfoVibrationS4A21 (S4A21_CN / DNF.exe) build script  [ASCII only!]
rem   产物 -> release\DfoVibrationS4A21.dll  (x86 32-bit)
rem   工具链: LLVM-MinGW UCRT (i686-w64-mingw32-gcc = clang 23)
rem 注意: 本文件必须保持纯 ASCII, 中文会破坏 cmd 解析。
rem ============================================================
setlocal

set TOOL=<USERPROFILE>\AppData\Local\Microsoft\WinGet\Packages\MartinStorsjo.LLVM-MinGW.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe\llvm-mingw-20260908-ucrt-x86_64\bin
set ROOT=%~dp0
set OUT=%ROOT%release

if not exist "%OUT%" mkdir "%OUT%"

echo [1/2] Building DfoVibrationS4A21.dll (x86, C) ...
"%TOOL%\i686-w64-mingw32-gcc.exe" -m32 -O2 -Wall -Wextra -Wno-unused-parameter ^
    -o "%OUT%\DfoVibrationS4A21.dll" ^
    "%ROOT%vib_dll.c" "%ROOT%hooks.c" "%ROOT%probe_stubs.s" ^
    -shared -luser32 -lkernel32 || goto :fail

echo [2/2] Building selftest_host.exe (x86, smoke test) ...
"%TOOL%\i686-w64-mingw32-gcc.exe" -m32 -O2 -o "%OUT%\selftest_host.exe" ^
    "%ROOT%selftest_host.c" || goto :fail

echo.
echo ============ BUILD OK ============
echo   %OUT%\DfoVibrationS4A21.dll
echo   %OUT%\selftest_host.exe   (冒烟测试: 期望 ClientPatchPluginInit 返回 0)
exit /b 0

:fail
echo.
echo BUILD FAILED.
exit /b 1
