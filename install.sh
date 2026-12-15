#!/usr/bin/env bash
# Instala la skill corpqa y el agente corpqa-empleado en ~/.claude/
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${HOME}/.claude"

echo "Instalando corpQA en ${DEST}"

if [ ! -d "${HERE}/skills/corpqa" ] || [ ! -f "${HERE}/agents/corpqa-empleado.md" ]; then
  echo "ERROR: no encuentro skills/corpqa o agents/corpqa-empleado.md. Ejecuta este script desde la raiz del repo." >&2
  exit 1
fi

if ! command -v python3 >/dev/null 2>&1 && ! command -v python >/dev/null 2>&1; then
  echo "AVISO: no encuentro Python. corpQA funciona, pero sin sus scripts de escaneo y validacion." >&2
fi

mkdir -p "${DEST}/skills" "${DEST}/agents"

# Si ya existe una version anterior, la guardamos antes de sobrescribir. La copia va fuera de
# skills/: alli Claude Code la cargaria como una segunda skill "corpqa".
if [ -d "${DEST}/skills/corpqa" ]; then
  mkdir -p "${DEST}/skills-backup"
  BACKUP="${DEST}/skills-backup/corpqa.$(date +%Y%m%d%H%M%S)"
  echo "  ya existe una instalacion; copia de seguridad en ${BACKUP}"
  mv "${DEST}/skills/corpqa" "${BACKUP}"
fi

cp -r "${HERE}/skills/corpqa" "${DEST}/skills/corpqa"
echo "  skills/corpqa/               instalada"

cp "${HERE}/agents/corpqa-empleado.md" "${DEST}/agents/corpqa-empleado.md"
echo "  agents/corpqa-empleado.md    instalado"

echo
echo "Listo. Reinicia Claude Code (o abre una sesion nueva) para que cargue el agente."
echo "Despues, dentro del proyecto que quieras auditar:  /corpqa"
