# Instala la skill corpqa y el agente corpqa-empleado en ~\.claude\
$ErrorActionPreference = "Stop"

$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$Dest = Join-Path $env:USERPROFILE ".claude"

Write-Host "Instalando corpQA en $Dest"

$Source = Join-Path $Here "skills\corpqa"
$Agent  = Join-Path $Here "agents\corpqa-empleado.md"
if (-not (Test-Path $Source) -or -not (Test-Path $Agent)) {
    Write-Error "No encuentro skills\corpqa o agents\corpqa-empleado.md. Ejecuta este script desde la raiz del repo."
    exit 1
}

if (-not (Get-Command python -ErrorAction SilentlyContinue) -and -not (Get-Command py -ErrorAction SilentlyContinue)) {
    Write-Warning "No encuentro Python. corpQA funciona, pero sin sus scripts de escaneo y validacion."
}

New-Item -ItemType Directory -Force -Path (Join-Path $Dest "skills") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Dest "agents") | Out-Null

# Si ya existe una version anterior, la guardamos antes de sobrescribir. La copia va fuera de
# skills\: alli Claude Code la cargaria como una segunda skill "corpqa".
$Target = Join-Path $Dest "skills\corpqa"
if (Test-Path $Target) {
    $BackupDir = Join-Path $Dest "skills-backup"
    New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
    $Backup = Join-Path $BackupDir ("corpqa." + (Get-Date -Format "yyyyMMddHHmmss"))
    Write-Host "  ya existe una instalacion; copia de seguridad en $Backup"
    Move-Item -Path $Target -Destination $Backup
}

Copy-Item -Path $Source -Destination $Target -Recurse
Write-Host "  skills\corpqa\               instalada"

Copy-Item -Path $Agent -Destination (Join-Path $Dest "agents\corpqa-empleado.md") -Force
Write-Host "  agents\corpqa-empleado.md    instalado"

Write-Host ""
Write-Host "Listo. Reinicia Claude Code (o abre una sesion nueva) para que cargue el agente."
Write-Host "Despues, dentro del proyecto que quieras auditar:  /corpqa"
