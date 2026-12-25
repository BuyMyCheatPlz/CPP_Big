@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0.."

set "ROOT=%CD%"
set "OUT=%ROOT%\bin"
if not exist "%OUT%\assets" mkdir "%OUT%\assets"

where g++ >nul 2>nul
if errorlevel 1 (
  echo [ERROR] g++ was not found on PATH. Install MinGW-w64 or use Visual Studio 2022.
  exit /b 1
)
where windres >nul 2>nul
if errorlevel 1 (
  echo [ERROR] windres was not found on PATH.
  exit /b 1
)

set "SOURCES="
for /r "%ROOT%\src" %%f in (*.cpp) do set "SOURCES=!SOURCES! "%%f""

echo [1/3] Compiling resources...
windres -I "%ROOT%" -i "%ROOT%\build\TankWar.rc" -O coff -o "%ROOT%\build\TankWar.res"
if errorlevel 1 exit /b 1

echo [2/3] Compiling and linking TankWar.exe...
g++ -std=c++17 -O2 -Wall -Wextra ^
  -DUNICODE -D_UNICODE -DNOMINMAX -D_WIN32_WINNT=0x0601 -D_CRT_SECURE_NO_WARNINGS ^
  -municode -mwindows -static -static-libgcc -static-libstdc++ ^
  -I "%ROOT%\src" %SOURCES% "%ROOT%\build\TankWar.res" ^
  -o "%OUT%\TankWar.exe" ^
  -lgdiplus -luser32 -lgdi32 -lwinmm -lshell32 -ldwmapi
if errorlevel 1 exit /b 1

echo [3/3] Copying runtime assets...
copy /Y "%ROOT%\assets\menu_background.png" "%OUT%\assets\menu_background.png" >nul
copy /Y "%ROOT%\assets\tankwar.ico" "%OUT%\assets\tankwar.ico" >nul

echo.
echo Build succeeded: %OUT%\TankWar.exe
endlocal
