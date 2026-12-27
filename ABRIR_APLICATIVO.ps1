$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $ProjectRoot

$PythonPath = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $PythonPath)) {
    throw "Ambiente virtual não encontrado. Siga a instalação descrita no README.md."
}

& $PythonPath -m streamlit run "streamlit_app.py" --server.headless=false --server.address=127.0.0.1

