@echo off
setlocal
title Instalar ambiente - Projeto Engenharia 2027
cd /d "%~dp0"

set "PYTHON_BASE="
where py.exe >nul 2>&1
if errorlevel 1 goto :procurar_python_path

py -3.12 -c "import sys" >nul 2>&1
if not errorlevel 1 set "PYTHON_BASE=py -3.12"

if defined PYTHON_BASE goto :criar_ambiente

py -3.11 -c "import sys" >nul 2>&1
if not errorlevel 1 set "PYTHON_BASE=py -3.11"

if defined PYTHON_BASE goto :criar_ambiente

:procurar_python_path
where python.exe >nul 2>&1
if not errorlevel 1 set "PYTHON_BASE=python"

if defined PYTHON_BASE goto :criar_ambiente

echo.
echo ERRO: Python nao foi encontrado.
echo Instale Python 3.11 ou 3.12 e execute este arquivo novamente.
echo.
pause
exit /b 1

:criar_ambiente
if exist "%~dp0.venv\Scripts\python.exe" goto :instalar_dependencias

echo.
echo Criando ambiente virtual do projeto...
%PYTHON_BASE% -m venv "%~dp0.venv"
if errorlevel 1 goto :erro

:instalar_dependencias
echo.
echo Instalando ou corrigindo as dependencias...
"%~dp0.venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :erro

"%~dp0.venv\Scripts\python.exe" -m pip install -r "%~dp0requirements-dev.txt"
if errorlevel 1 goto :erro

echo.
echo Ambiente instalado com sucesso.
echo Agora execute ABRIR_APLICATIVO.bat.
echo.
pause
exit /b 0

:erro
echo.
echo ERRO: a instalacao nao foi concluida. Revise a mensagem acima.
echo.
pause
exit /b 1
