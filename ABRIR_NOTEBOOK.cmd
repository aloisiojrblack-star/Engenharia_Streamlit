@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0ABRIR_NOTEBOOK.ps1"
if errorlevel 1 pause

