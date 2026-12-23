@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0VALIDAR_ANTES_PUBLICAR.ps1"
if errorlevel 1 pause

