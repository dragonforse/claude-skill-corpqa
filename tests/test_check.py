"""Tests de scripts/corpqa_check.py: evidencia, cortafuegos, rechazados, estado y cierre."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "corpqa" / "scripts"))
import corpqa_check as cc  # noqa: E402

TEMPLATES = Path(__file__).resolve().parents[1] / "skills" / "corpqa" / "templates"

GOOD_FINDING = """
### E4-01 · Inyección SQL en la búsqueda de productos
- **Severidad:** Crítico
- **Categoría:** Seguridad
- **Tipo:** Defecto
- **Estado:** Nuevo
- **Ubicación:** `src/api/products.ts:42` · GET /api/products?q=
- **Escenario de fallo:** Un visitante envía q=' OR 1=1 -- y la consulta concatenada devuelve todos los productos ocultos.
- **Evidencia:** db.query("SELECT * FROM products WHERE name LIKE '%" + q + "%'")
- **Recomendación:** Usar una consulta parametrizada con el query builder del proyecto.
"""

VERDICT_OK = "\n## Veredicto\n- **Veredicto:** NO CONFORME\n- **Motivo:** E4-01 abierto\n"

STATE = """# CORPQA_STATE

## Sesión

- **Estado actual:** P2_CONSOLIDACION
- **Ronda:** 2
- **Nivel de exigencia:** Producción estándar
- **Empleados (N):** 3
- **Objetivo (congelado):** Vender productos artesanales en línea.

## Plantilla de empleados

| ID | Rol | Persona | Nivel técnico | Prioridad dominante | Choca con |
|---|---|---|---|---|---|
| E1 | AppSec | Ana | experto | seguridad | E3 |
| E2 | QA | Luis | alto | corrección | E3 |
| E3 | Usuario final | Marta | bajo | simplicidad | E1 |

## Corregido

| ID | Severidad | Título | Ubicación | Ronda corregido | Verificado en ronda |
|---|---|---|---|---|---|
| CQ-001 | Crítico | Inyección SQL | `src/api/products.ts:42` | 1 | 2 |

## Pendiente

| ID | Severidad | Título | Ubicación | Estado | Motivo | Desde ronda |
|---|---|---|---|---|---|---|
{pending}

## Rechazado por el usuario

| ID | Severidad | Título | Ubicación | Categoría | Ronda | Riesgo aceptado | Motivo del usuario |
|---|---|---|---|---|---|---|---|
| CQ-005 | Medio | Bloquear tras 5 intentos | `src/auth/login.ts:10` | Seguridad | 1 | no | Prefiere retraso progresivo |
"""


def state(pending: str = "") -> str:
    return STATE.replace("{pending}", pending)


class ReportTests(unittest.TestCase):
    def test_valid_employee_finding_passes(self) -> None:
        result = cc.check_report("# Informe\n- **Ronda:** 1\n## Hallazgos\n" + GOOD_FINDING + VERDICT_OK, None, None)
        self.assertTrue(result.ok, result.errors)
        self.assertEqual(result.info["by_severity"]["Crítico"], 1)

    def test_accents_are_optional_in_values(self) -> None:
        text = GOOD_FINDING.replace("Crítico", "Critico") + VERDICT_OK
        self.assertTrue(cc.check_report(text, None, 1).ok)

    def test_generic_location_and_scenario_fail(self) -> None:
        text = GOOD_FINDING.replace("`src/api/products.ts:42` · GET /api/products?q=", "el backend") \
                           .replace("Un visitante envía q=' OR 1=1 -- y la consulta concatenada devuelve todos los productos ocultos.", "Es inseguro.")
        errors = cc.check_report(text, None, 1).errors
        self.assertTrue(any("ubicación" in e for e in errors), errors)
        self.assertTrue(any("genérico" in e for e in errors), errors)

    def test_missing_field_and_bad_severity(self) -> None:
        text = GOOD_FINDING.replace("- **Recomendación:** Usar una consulta parametrizada con el query builder del proyecto.\n", "") \
                           .replace("Crítico", "Urgente")
        errors = cc.check_report(text, None, 1).errors
        self.assertTrue(any("Recomendación" in e for e in errors), errors)
        self.assertTrue(any("Urgente" in e for e in errors), errors)

    def test_firewall_blocks_new_medium_in_round_two(self) -> None:
        text = GOOD_FINDING.replace("Crítico", "Medio") + "\n## Veredicto\n- **Veredicto:** CONFORME\n"
        errors = cc.check_report(text, None, 2).errors
        self.assertTrue(any("cortafuegos" in e for e in errors), errors)

    def test_firewall_allows_regression_in_round_two(self) -> None:
        text = GOOD_FINDING.replace("Crítico", "Medio").replace("**Estado:** Nuevo", "**Estado:** Regresión")
        text += "\n## Veredicto\n- **Veredicto:** CONFORME CON RESERVAS\n"
        self.assertTrue(cc.check_report(text, None, 2).ok)

    def test_verdict_required_in_every_round(self) -> None:
        errors = cc.check_report(GOOD_FINDING, None, 1).errors
        self.assertTrue(any("Veredicto" in e for e in errors), errors)

    def test_rejected_id_cannot_return(self) -> None:
        text = GOOD_FINDING.replace("E4-01", "CQ-005") + "- **Reportado por:** E1\n"
        errors = cc.check_report("# AUDIT_REPORT_v2\n" + text, state(), 2).errors
        self.assertTrue(any("rechazó" in e for e in errors), errors)

    def test_same_place_as_rejected_warns(self) -> None:
        text = GOOD_FINDING.replace("src/api/products.ts:42", "src/auth/login.ts:18") + VERDICT_OK
        result = cc.check_report(text, state(), 1)
        self.assertTrue(result.ok)
        self.assertTrue(any("CQ-005" in w for w in result.warnings), result.warnings)

    def test_audit_report_requires_cq_ids_and_reporters(self) -> None:
        errors = cc.check_report("# AUDIT_REPORT_v1\n" + GOOD_FINDING, None, 1).errors
        self.assertTrue(any("CQ-###" in e for e in errors), errors)

    def test_empty_report_marker(self) -> None:
        result = cc.check_report("# Informe\n## Hallazgos\nSin hallazgos\n## Veredicto\n- **Veredicto:** CONFORME\n", None, 1)
        self.assertTrue(result.ok)
        self.assertEqual(result.warnings, [])

    def test_templates_have_no_real_findings(self) -> None:
        # Las plantillas usan marcadores (<n>), no IDs reales: no deben parsearse como hallazgos.
        for name in ("EMPLOYEE_REPORT.md", "AUDIT_REPORT.md"):
            text = (TEMPLATES / name).read_text(encoding="utf-8")
            self.assertEqual(cc.parse_findings(text), [], name)


class StateTests(unittest.TestCase):
    def test_valid_state(self) -> None:
        result = cc.check_state(state())
        self.assertTrue(result.ok, result.errors)
        self.assertEqual(result.info["corrected"], 1)

    def test_template_state_is_valid_in_f0(self) -> None:
        result = cc.check_state((TEMPLATES / "CORPQA_STATE.md").read_text(encoding="utf-8"))
        self.assertTrue(result.ok, result.errors)

    def test_id_in_two_lists_fails(self) -> None:
        pending = "| CQ-001 | Alto | Otra vez | `x.ts:1` | Reabierto | por decidir | 2 |"
        errors = cc.check_state(state(pending)).errors
        self.assertTrue(any("CQ-001" in e and "Pendiente" in e for e in errors), errors)

    def test_rejected_high_requires_risk_acceptance(self) -> None:
        text = state().replace("| CQ-005 | Medio |", "| CQ-005 | Alto |")
        errors = cc.check_state(text).errors
        self.assertTrue(any("Riesgo aceptado" in e for e in errors), errors)

    def test_bad_state_and_roster_mismatch(self) -> None:
        text = state().replace("P2_CONSOLIDACION", "IMPLEMENTANDO").replace("**Empleados (N):** 3", "**Empleados (N):** 4")
        errors = cc.check_state(text).errors
        self.assertTrue(any("Estado actual" in e for e in errors), errors)
        self.assertTrue(any("plantilla" in e for e in errors), errors)


VERDICTS = """
## Veredictos del panel

| Empleado | Rol | Veredicto | Motivo |
|---|---|---|---|
| E1 | AppSec | CONFORME | |
| E2 | QA | CONFORME CON RESERVAS | Medio pendiente |
| E3 | Usuario final | {e3} | |
"""


class CloseTests(unittest.TestCase):
    def test_close_ready(self) -> None:
        audit = "# AUDIT_REPORT_v2\n## Plan de mejoras priorizado\nSin hallazgos\n" + VERDICTS.replace("{e3}", "CONFORME")
        result = cc.close_check(state(), audit)
        self.assertTrue(result.ok, result.errors)
        self.assertTrue(result.info["close_ready"])

    def test_pending_high_blocks(self) -> None:
        pending = "| CQ-009 | Alto | Sesión sin expirar | `src/auth/session.ts:5` | Nuevo | diferido | 2 |"
        audit = "# AUDIT_REPORT_v2\n" + VERDICTS.replace("{e3}", "CONFORME")
        errors = cc.close_check(state(pending), audit).errors
        self.assertTrue(any("CQ-009" in e for e in errors), errors)

    def test_non_conforming_or_missing_verdict_blocks(self) -> None:
        audit = "# AUDIT_REPORT_v2\n" + VERDICTS.replace("{e3}", "NO CONFORME")
        self.assertFalse(cc.close_check(state(), audit).ok)
        audit_missing = "# AUDIT_REPORT_v2\n" + VERDICTS.replace("| E3 | Usuario final | {e3} | |\n", "")
        errors = cc.close_check(state(), audit_missing).errors
        self.assertTrue(any("E3" in e for e in errors), errors)


class CliTests(unittest.TestCase):
    def test_missing_file_is_usage_error(self) -> None:
        self.assertEqual(cc.main(["state", "no-existe.md"]), 2)


if __name__ == "__main__":
    unittest.main()
