$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $PSScriptRoot
$python = Join-Path $raiz ".venv\Scripts\python.exe"
$temporarios = Join-Path $raiz "tmp"
New-Item -ItemType Directory -Path $temporarios -Force | Out-Null

Push-Location -LiteralPath $raiz
try {
    & $python -X utf8 -m src.automacoes_dados alertas *>> (Join-Path $temporarios "alertas_agendamento.log")
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}
