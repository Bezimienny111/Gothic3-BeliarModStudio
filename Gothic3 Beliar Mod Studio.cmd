@echo off
setlocal
cd /d "%~dp0"
title Gothic3 Beliar Mod Studio
if not defined GOTHIC3_DIR if exist "D:\Steam\steamapps\common\Gothic 3\Data" set "GOTHIC3_DIR=D:\Steam\steamapps\common\Gothic 3"
if not defined GOTHIC3_DIR if exist "%ProgramFiles(x86)%\Steam\steamapps\common\Gothic 3\Data" set "GOTHIC3_DIR=%ProgramFiles(x86)%\Steam\steamapps\common\Gothic 3"
if not defined GOTHIC3_DIR set /p "GOTHIC3_DIR=Gothic 3 folder / Katalog Gothic 3: "
python -B app.py
if errorlevel 1 pause
