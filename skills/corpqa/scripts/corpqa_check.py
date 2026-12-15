#!/usr/bin/env python3
"""Validador determinista de los artefactos de corpQA. Solo biblioteca estándar.

Convierte en comprobaciones mecánicas las salvaguardas que no deben depender del criterio
del modelo: evidencia obligatoria, cortafuegos desde la Ronda 2, rechazados que no vuelven,
coherencia del estado y criterio de cierre.

Subcomandos:
    report <informe.md> [--state CORPQA_STATE.md] [--round N]
        Valida un informe de empleado o un AUDIT_REPORT.
    state <CORPQA_STATE.md>
        Valida la estructura y coherencia del archivo de estado.
    close-check <CORPQA_STATE.md> <AUDIT_REPORT_vX.md>
        Comprueba las condiciones 1 y 2 del criterio de cierre.

Añade --json para salida legible por máquina.
Códigos de salida: 0 sin errores (puede haber avisos), 1 hay errores o el cierre no se
cumple, 2 error de uso o archivo ilegible.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

SEVERITIES = ("Crítico", "Alto", "Medio", "Bajo")
CATEGORIES = ("Funcionalidad", "Visual", "Usabilidad", "Seguridad", "Rendimiento", "Errores", "Accesibilidad")
TYPES = ("Defecto", "Ausencia crítica")
STATUSES = ("Nuevo", "Persistente", "Reabierto", "Regresión")
VERDICTS = ("CONFORME", "CONFORME CON RESERVAS", "NO CONFORME")
STATES = (
    "F0_CONFIG", "P1_RONDA", "P2_CONSOLIDACION", "P3_GATE1", "P4_IMPLEMENTACION",
    "P5_GATE2", "P6_RELEASE_READY", "CERRADO_SIN_RELEASE",
)
REQUIRED_FIELDS = ("Severidad", "Categoría", "Tipo", "Estado", "Ubicación", "Escenario de fallo", "Recomendación")
MIN_SCENARIO_CHARS = 40

FINDING_HEADER = re.compile(r"^###\s+((?:CQ-\d{3,})|(?:E\d+-\d{2,}))\s+·\s+(.+?)\s*$")
FIELD_LINE = re.compile(r"^\s*-\s+\*\*(.+?):\*\*\s*(.*)$")
# Una ubicación válida nombra un archivo (con extensión o ruta), una ruta HTTP, un comando
# o un flujo/componente explícito. Lo genérico ("la app", "el backend") no pasa.
LOCATION_EVIDENCE = re.compile(
    r"[\w@.-]+/[\w@./-]+"            # ruta con carpeta
    r"|[\w@-]+\.[A-Za-z]{1,6}\b"      # archivo con extensión
    r"|\b(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+/"
    r"|\b(Flujo|Componente|Pantalla|Comando|Ruta)\s*:",
    re.IGNORECASE,
)


def fold(text: str) -> str:
    """Minúsculas sin tildes, para comparar valores escritos con o sin acentos."""
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(c for c in normalized if not unicodedata.combining(c)).lower().strip()


def canonical(value: str, allowed: tuple[str, ...]) -> str | None:
    cleaned = value.strip().strip("`*_ ").rstrip(".")
    for option in allowed:
        if fold(cleaned) == fold(option):
            return option
    return None


@dataclass
class Finding:
    fid: str
    title: str
    line: int
    fields: dict[str, str] = field(default_factory=dict)


@dataclass
class Result:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    info: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors


def strip_comments(text: str) -> str:
    """Quita comentarios HTML conservando los saltos de línea (para no desplazar números)."""
    return re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)


def parse_findings(text: str) -> list[Finding]:
    findings: list[Finding] = []
    current: Finding | None = None
    for number, line in enumerate(strip_comments(text).splitlines(), start=1):
        header = FINDING_HEADER.match(line)
        if header:
            current = Finding(header.group(1), header.group(2), number)
            findings.append(current)
            continue
        if line.startswith("#"):
            current = None
            continue
        if current is not None:
            match = FIELD_LINE.match(line)
            if match:
                current.fields[match.group(1).strip()] = match.group(2).strip()
    return findings


def header_field(text: str, name: str) -> str | None:
    pattern = re.compile(rf"^\s*-\s+\*\*{re.escape(name)}:\*\*\s*(.+)$", re.M)
    match = pattern.search(strip_comments(text))
    return match.group(1).strip() if match else None


def section(text: str, title: str) -> str:
    """Contenido de una sección `## title` hasta la siguiente sección de nivel 2."""
    match = re.search(rf"^##\s+{re.escape(title)}\s*$(.*?)(?=^##\s|\Z)", strip_comments(text), re.M | re.S)
    return match.group(1) if match else ""


def table_rows(block: str) -> list[list[str]]:
    rows = []
    for line in block.splitlines():
        line = line.strip()
        if not line.startswith("|") or re.fullmatch(r"\|[\s:|-]+\|", line):
            continue
        rows.append([cell.strip() for cell in line.strip("|").split("|")])
    return rows[1:] if rows else []  # la primera fila es la cabecera


def location_key(location: str) -> str:
    """Archivo citado en una ubicación, sin número de línea, para detectar reinsistencias."""
    match = re.search(r"`([^`]+)`", location)
    target = match.group(1) if match else location
    target = re.split(r"[\s·]", target.strip(), maxsplit=1)[0]
    return fold(re.sub(r":\d+(-\d+)?$", "", target))


@dataclass
class StateItem:
    fid: str
    severity: str
    title: str
    location: str
    extra: list[str]


def parse_state(text: str) -> dict:
    lists = {}
    for name in ("Corregido", "Pendiente", "Rechazado por el usuario"):
        items = []
        for row in table_rows(section(text, name)):
            if row and re.fullmatch(r"CQ-\d{3,}", row[0]):
                padded = row + [""] * (4 - len(row))
                items.append(StateItem(padded[0], padded[1], padded[2], padded[3], padded[4:]))
        lists[name] = items
    employees = [row for row in table_rows(section(text, "Plantilla de empleados")) if row and re.fullmatch(r"E\d+", row[0])]
    n_raw = header_field(text, "Empleados (N)")
    return {
        "state": (header_field(text, "Estado actual") or "").strip("` "),
        "round": header_field(text, "Ronda"),
        "n": int(n_raw) if n_raw and n_raw.strip().isdigit() else None,
        "employees": employees,
        "lists": lists,
    }


def check_report(text: str, state_text: str | None, round_number: int | None) -> Result:
    result = Result()
    findings = parse_findings(text)
    is_audit = any(f.fid.startswith("CQ-") for f in findings) or text.lstrip().startswith("# AUDIT_REPORT")

    if round_number is None:
        raw = header_field(text, "Ronda")
        if raw and raw.strip().isdigit():
            round_number = int(raw.strip())
    if round_number is None:
        result.warnings.append("no se indicó la ronda (--round o campo **Ronda:**); se asume 1")
        round_number = 1

    rejected: list[StateItem] = []
    if state_text is not None:
        rejected = parse_state(state_text)["lists"]["Rechazado por el usuario"]
    rejected_ids = {item.fid for item in rejected}

    if not findings and "sin hallazgos" not in fold(text):
        result.warnings.append("no hay bloques de hallazgo (### ID · título) ni la marca 'Sin hallazgos'")

    seen: set[str] = set()
    for finding in findings:
        where = f"{finding.fid} (línea {finding.line})"
        if finding.fid in seen:
            result.errors.append(f"{where}: ID duplicado en el informe")
        seen.add(finding.fid)

        missing = [name for name in REQUIRED_FIELDS if not finding.fields.get(name)]
        if missing:
            result.errors.append(f"{where}: faltan campos obligatorios: {', '.join(missing)}")

        severity = canonical(finding.fields.get("Severidad", ""), SEVERITIES)
        category = canonical(finding.fields.get("Categoría", ""), CATEGORIES)
        ftype = canonical(finding.fields.get("Tipo", ""), TYPES)
        status = canonical(finding.fields.get("Estado", ""), STATUSES)
        for label, raw, value, allowed in (
            ("Severidad", finding.fields.get("Severidad"), severity, SEVERITIES),
            ("Categoría", finding.fields.get("Categoría"), category, CATEGORIES),
            ("Tipo", finding.fields.get("Tipo"), ftype, TYPES),
            ("Estado", finding.fields.get("Estado"), status, STATUSES),
        ):
            if raw and value is None:
                result.errors.append(f"{where}: {label} '{raw}' no es válido ({' · '.join(allowed)})")

        location = finding.fields.get("Ubicación", "")
        if location and not LOCATION_EVIDENCE.search(location):
            result.errors.append(f"{where}: la ubicación no cita archivo, ruta, comando ni flujo concreto: '{location}'")
        scenario = finding.fields.get("Escenario de fallo", "")
        if scenario and len(scenario) < MIN_SCENARIO_CHARS:
            result.errors.append(f"{where}: el escenario de fallo es demasiado genérico (menos de {MIN_SCENARIO_CHARS} caracteres)")

        if is_audit and finding.fid.startswith("E"):
            result.errors.append(f"{where}: un AUDIT_REPORT debe usar IDs CQ-###, no IDs de empleado")
        if is_audit and not finding.fields.get("Reportado por"):
            result.errors.append(f"{where}: falta **Reportado por:** en el AUDIT_REPORT")

        # Cortafuegos contra bucles: desde la Ronda 2 solo entran hallazgos nuevos graves.
        if round_number >= 2 and status == "Nuevo" and severity in ("Medio", "Bajo"):
            result.errors.append(
                f"{where}: cortafuegos de Ronda {round_number}: un hallazgo Nuevo debe ser Crítico o Alto (es {severity})")
        if round_number >= 2 and status == "Regresión" and severity == "Bajo" and category == "Visual":
            result.errors.append(f"{where}: cortafuegos: las regresiones cosméticas no se reportan desde la Ronda 2")

        if finding.fid in rejected_ids:
            result.errors.append(f"{where}: el usuario rechazó este ítem; no puede volver a proponerse")
        elif rejected and location:
            key = location_key(location)
            for item in rejected:
                same_place = key and key == location_key(item.location)
                same_category = category and item.extra and canonical(item.extra[0], CATEGORIES) == category
                if same_place and same_category:
                    result.warnings.append(
                        f"{where}: misma ubicación y categoría que el rechazado {item.fid} ('{item.title}'): "
                        "comprueba que no es una reinsistencia")

    verdict_raw = header_field(text, "Veredicto")
    if verdict_raw is not None and verdict_raw.startswith("<"):
        verdict_raw = None  # marcador de plantilla sin rellenar
    if not is_audit and verdict_raw is not None:
        verdict = canonical(verdict_raw, VERDICTS)
        if verdict is None:
            result.errors.append(f"veredicto '{verdict_raw}' no es válido ({' · '.join(VERDICTS)})")
        if verdict == "NO CONFORME":
            reason = header_field(text, "Motivo") or ""
            if not re.search(r"\b(CQ-\d{3,}|E\d+-\d{2,})\b", reason):
                result.warnings.append("NO CONFORME sin citar un Crítico o Alto abierto: el Auditor lo registrará como CONFORME CON RESERVAS")
    # El veredicto es obligatorio en todas las rondas: sin él no se puede evaluar el cierre,
    # ni siquiera cuando la Ronda 1 sale limpia.
    if not is_audit and verdict_raw is None:
        result.errors.append("falta **Veredicto:** (obligatorio en todas las rondas)")

    counts = {s: 0 for s in SEVERITIES}
    for finding in findings:
        sev = canonical(finding.fields.get("Severidad", ""), SEVERITIES)
        if sev:
            counts[sev] += 1
    result.info = {"kind": "audit" if is_audit else "employee", "round": round_number,
                   "findings": len(findings), "by_severity": counts}
    return result


def check_state(text: str) -> Result:
    result = Result()
    parsed = parse_state(text)
    state = parsed["state"]
    if state not in STATES:
        result.errors.append(f"Estado actual '{state}' no es válido ({', '.join(STATES)})")
    if not (parsed["round"] or "").strip().isdigit():
        result.errors.append("falta **Ronda:** con un número")
    if parsed["n"] is None:
        result.errors.append("falta **Empleados (N):** con un número")
    elif state != "F0_CONFIG":
        if not 3 <= parsed["n"] <= 8:
            result.warnings.append(f"N={parsed['n']} fuera del rango recomendado 3–8")
        if len(parsed["employees"]) != parsed["n"]:
            result.errors.append(
                f"la plantilla tiene {len(parsed['employees'])} empleados y N={parsed['n']}")
    for name in ("Objetivo (congelado)", "Nivel de exigencia"):
        value = header_field(text, name)
        if state != "F0_CONFIG" and (not value or value.startswith("<")):
            result.errors.append(f"falta **{name}:** (se fija al aprobar F0)")

    owner: dict[str, str] = {}
    for list_name, items in parsed["lists"].items():
        for item in items:
            if item.fid in owner:
                result.errors.append(f"{item.fid} aparece en '{owner[item.fid]}' y en '{list_name}'")
            owner[item.fid] = list_name
            if canonical(item.severity, SEVERITIES) is None:
                result.errors.append(f"{item.fid} en '{list_name}': severidad '{item.severity}' no válida")

    for item in parsed["lists"]["Rechazado por el usuario"]:
        severity = canonical(item.severity, SEVERITIES)
        accepted = item.extra[2] if len(item.extra) > 2 else ""
        if severity in ("Crítico", "Alto") and fold(accepted) not in ("si", "sí"):
            result.errors.append(f"{item.fid} es {severity} y está rechazado sin 'Riesgo aceptado: sí'")

    pending = parsed["lists"]["Pendiente"]
    result.info = {
        "state": state,
        "round": parsed["round"],
        "n": parsed["n"],
        "corrected": len(parsed["lists"]["Corregido"]),
        "pending": len(pending),
        "rejected": len(parsed["lists"]["Rechazado por el usuario"]),
        "pending_blocking": [i.fid for i in pending if canonical(i.severity, SEVERITIES) in ("Crítico", "Alto")],
    }
    return result


def close_check(state_text: str, audit_text: str) -> Result:
    result = check_state(state_text)
    blocking = result.info.get("pending_blocking", [])
    if blocking:
        result.errors.append(f"condición 1: quedan Críticos o Altos pendientes: {', '.join(blocking)}")

    open_blocking = [
        f.fid for f in parse_findings(audit_text)
        if canonical(f.fields.get("Severidad", ""), SEVERITIES) in ("Crítico", "Alto")
        and f.fid not in {i.fid for i in parse_state(state_text)["lists"]["Rechazado por el usuario"]}
    ]
    if open_blocking:
        result.errors.append(f"condición 1: el informe tiene Críticos o Altos en el plan: {', '.join(open_blocking)}")

    verdicts = {}
    for row in table_rows(section(audit_text, "Veredictos del panel")):
        if row and re.fullmatch(r"E\d+", row[0]) and len(row) >= 3:
            verdicts[row[0]] = canonical(row[2], VERDICTS)
    expected = [row[0] for row in parse_state(state_text)["employees"]]
    missing = [e for e in expected if e not in verdicts]
    if missing:
        result.errors.append(f"condición 2: faltan veredictos de: {', '.join(missing)}")
    against = [e for e, v in verdicts.items() if v not in ("CONFORME", "CONFORME CON RESERVAS")]
    if against:
        result.errors.append(f"condición 2: no conformes o veredicto inválido: {', '.join(sorted(against))}")

    result.info["close_ready"] = result.ok
    result.warnings.append("condición 3 (validación local en verde) no se comprueba aquí: revisa la última IMPLEMENTACION_vX.md")
    return result


def read(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise SystemExit(f"error: no puedo leer {path}: {exc}") from exc


def emit(result: Result, as_json: bool) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if as_json:
        print(json.dumps({"ok": result.ok, "errors": result.errors, "warnings": result.warnings,
                          "info": result.info}, ensure_ascii=False, indent=2))
    else:
        for error in result.errors:
            print(f"ERROR  {error}")
        for warning in result.warnings:
            print(f"AVISO  {warning}")
        print(("OK" if result.ok else "FALLA") + "  " + json.dumps(result.info, ensure_ascii=False))
    return 0 if result.ok else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validador de artefactos de corpQA.")
    parser.add_argument("--json", action="store_true", help="salida JSON")
    sub = parser.add_subparsers(dest="command", required=True)

    p_report = sub.add_parser("report", help="valida un informe de empleado o un AUDIT_REPORT")
    p_report.add_argument("report")
    p_report.add_argument("--state", help="CORPQA_STATE.md para comprobar rechazados")
    p_report.add_argument("--round", type=int, help="número de ronda (si no, se lee del informe)")

    p_state = sub.add_parser("state", help="valida CORPQA_STATE.md")
    p_state.add_argument("state")

    p_close = sub.add_parser("close-check", help="comprueba el criterio de cierre")
    p_close.add_argument("state")
    p_close.add_argument("audit_report")

    args = parser.parse_args(argv)
    try:
        if args.command == "report":
            state_text = read(args.state) if args.state else None
            result = check_report(read(args.report), state_text, args.round)
        elif args.command == "state":
            result = check_state(read(args.state))
        else:
            result = close_check(read(args.state), read(args.audit_report))
    except SystemExit as exc:
        print(exc, file=sys.stderr)
        return 2
    return emit(result, args.json)


if __name__ == "__main__":
    sys.exit(main())
