@echo off
setlocal
title Projeto Engenharia 2027
cd /d "%~dp0"

set "PYTHON="
set "CHECK_ONLY="
if /I "%~1"=="--check" set "CHECK_ONLY=1"

rem Usa sempre o ambiente virtual exclusivo deste projeto.
if exist "%~dp0.venv\Scripts\python.exe" set "PYTHON=%~dp0.venv\Scripts\python.exe"

if defined PYTHON goto :verificar_ambiente

echo.
echo ERRO: o ambiente virtual do Projeto Engenharia nao foi encontrado.
echo Execute INSTALAR_AMBIENTE.bat ou siga a instalacao descrita no README.md.
echo.
pause
exit /b 1

:verificar_ambiente
"%PYTHON%" -c "import altair, openpyxl, pandas, streamlit" >nul 2>&1
if not errorlevel 1 goto :verificar_base

echo.
echo ERRO: o ambiente existe, mas as dependencias do aplicativo estao incompletas.
echo Execute INSTALAR_AMBIENTE.bat para corrigir a instalacao.
echo.
pause
exit /b 1

:verificar_base
if exist "%~dp0outputs\projeto_engenharia_v1\base_dados_engenharia_18_meses.xlsx" goto :iniciar

echo.
echo ERRO: a base ficticia do aplicativo nao foi encontrada.
echo Arquivo esperado:
echo outputs\projeto_engenharia_v1\base_dados_engenharia_18_meses.xlsx
echo.
pause
exit /b 1

:iniciar
if defined CHECK_ONLY (
    echo Inicializacao local validada com sucesso.
    exit /b 0
)

echo.
echo Abrindo Projeto Engenharia 2027 no navegador...
echo Nao feche esta janela enquanto estiver usando o aplicativo.
echo Para encerrar, pressione Ctrl+C nesta janela.
echo.
"%PYTHON%" -m streamlit run "%~dp0streamlit_app.py" --server.headless=false --server.address=127.0.0.1

if errorlevel 1 (
    echo.
    echo O aplicativo foi encerrado com erro. Revise a mensagem acima.
    pause
)

endlocal
