@echo off
setlocal
cd /d "%~dp0"
if not defined VSINSTALLDIR for /f "usebackq tokens=*" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSINSTALLDIR=%%i"
if not defined VSINSTALLDIR if exist "V:\SDK\VS\VC\Auxiliary\Build\vcvars32.bat" set "VSINSTALLDIR=V:\SDK\VS"
if not defined VSINSTALLDIR exit /b 1
call "%VSINSTALLDIR%\VC\Auxiliary\Build\vcvars32.bat" >nul
if errorlevel 1 exit /b 1
if not exist build mkdir build
cl /nologo /std:c++17 /EHsc /O2 /MT /utf-8 /Fo:build\terrain_cook.obj /Fe:build\terrain_cook.exe terrain_cook.cpp
