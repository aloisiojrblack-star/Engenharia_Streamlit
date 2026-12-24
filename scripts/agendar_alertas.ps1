param(
    [ValidatePattern('^([01][0-9]|2[0-3]):[0-5][0-9]$')]
    [string]$Horario = "08:00",
    [switch]$Registrar
)

$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $PSScriptRoot
$executar = Join-Path $PSScriptRoot "executar_alertas.ps1"
$nomeTarefa = "Projeto Engenharia - Alertas demonstrativos"
$hora = [datetime]::ParseExact($Horario, "HH:mm", [cultureinfo]::InvariantCulture)
$powershell = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
$argumentos = '-NoProfile -WindowStyle Hidden -File "' + $executar + '"'

if (-not $Registrar) {
    Write-Output "Tarefa: $nomeTarefa"
    Write-Output "Diariamente às $Horario, no usuário atual."
    Write-Output "$powershell $argumentos"
    exit 0
}

$usuario = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$acao = New-ScheduledTaskAction -Execute $powershell -Argument $argumentos -WorkingDirectory $raiz
$gatilho = New-ScheduledTaskTrigger -Daily -At $hora
Register-ScheduledTask -TaskName $nomeTarefa -Action $acao -Trigger $gatilho -User $usuario -RunLevel Limited
