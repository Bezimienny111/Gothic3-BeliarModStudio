@echo off
setlocal
if not "%~1"=="" goto cli
cd /d "%~dp0"
title Gothic3 Beliar Mod Studio
python -B app.py
if errorlevel 1 pause
exit /b

:cli
python -B "%~dp0app.py" %*
exit /b %errorlevel%
