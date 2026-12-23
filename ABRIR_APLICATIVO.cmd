@echo off
setlocal
cd /d "%~dp0"
call "%~dp0ABRIR_APLICATIVO.bat"
if errorlevel 1 pause

