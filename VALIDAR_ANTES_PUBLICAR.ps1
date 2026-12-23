$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $ProjectRoot

$PythonPath = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $PythonPath)) {
    throw "Ambiente virtual não encontrado. Siga a instalação descrita no README.md."
}

Write-Host "1/3 Compilando módulos..." -ForegroundColor Cyan
& $PythonPath -m compileall -q "streamlit_app.py" "app_pages" "src"
if ($LASTEXITCODE -ne 0) { throw "Falha na compilação." }

Write-Host "2/3 Executando testes..." -ForegroundColor Cyan
& $PythonPath -m pytest -q -p no:cacheprovider
if ($LASTEXITCODE -ne 0) { throw "Falha nos testes." }

Write-Host "3/3 Auditando a base fictícia..." -ForegroundColor Cyan
& $PythonPath -X utf8 -c "from src.dados import carregar_base_excel, validar_base; a=validar_base(carregar_base_excel()); print(a.to_string(index=False)); raise SystemExit(0 if a['status'].eq('OK').all() else 1)"
if ($LASTEXITCODE -ne 0) { throw "Falha na auditoria da base." }

Write-Host "Validação concluída: projeto pronto para revisão humana." -ForegroundColor Green

