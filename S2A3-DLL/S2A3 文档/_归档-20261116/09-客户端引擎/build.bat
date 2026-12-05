@echo off
rem DNF independent engine build (w64devkit g++ + D3D9 + zlib + winsock)
rem 2026-11-14: fixed - previous version compiled only main.cpp and could not link.
setlocal
set W64=C:\Tools\w64devkit
if not exist "%W64%\bin\g++.exe" (
  echo [ERROR] toolchain not found: %W64%\bin\g++.exe
  exit /b 1
)
set PATH=%W64%\bin;%PATH%
if not exist build mkdir build
set SRC=src\main.cpp src\asset.cpp src\pvf.cpp src\asset_db.cpp src\world.cpp src\net.cpp src\net_game.cpp src\renderer.cpp src\text.cpp src\ui.cpp third_party\tinyaes\aes.c
echo [build] engine.exe ...
g++.exe -std=c++17 -O2 -Wall -mwindows -o build\engine.exe %SRC% ^
  -Ithird_party\tinyaes -Ithird_party\stb -Ithird_party\zlib-1.3.1 ^
  third_party\zlib-1.3.1\libz.a -ld3d9 -luser32 -lgdi32 -lws2_32 -limm32 -static -static-libgcc -static-libstdc++
if errorlevel 1 (
  echo [ERROR] build failed
  exit /b 1
)
echo [ok] build\engine.exe
endlocal