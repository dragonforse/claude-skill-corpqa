# AUDIT_REPORT_v<R> · <proyecto>

- **Ronda:** <R>
- **Fecha:** AAAA-MM-DD
- **Nivel de exigencia:** <nivel>
- **Panel:** <N> empleados — <E1 rol, E2 rol, …>
- **Informe anterior:** <AUDIT_REPORT_v(R-1).md | —>

<!-- Solo desde la Ronda 5 sin cierre: -->
> **⚠ Alerta de no convergencia.** <Críticos/Altos abiertos y cerrados por ronda, ítems que
> reaparecen, y las tres opciones: seguir, rebajar nivel, cerrar sin release.>

## Resumen ejecutivo

| Severidad | Nuevos | Persistentes / Reabiertos | Regresiones | Total abiertos |
|---|---|---|---|---|
| Crítico | | | | |
| Alto | | | | |
| Medio | | | | |
| Bajo | | | | |

- **Corregidos y verificados esta ronda:** <n> (<IDs>)
- **Estado frente al release:** <🔴 bloqueado por N Críticos/Altos | 🟡 sin bloqueantes, quedan Medios | 🟢 listo>
- **En una frase:** <lo más importante que el usuario debe saber>

## Criterio de cierre

| Condición | Estado |
|---|---|
| Sin Críticos ni Altos pendientes | ✅ / ❌ (<IDs>) |
| Todos los empleados conformes | ✅ / ❌ (<quién no y por qué>) |
| Validación local en verde | ✅ / ❌ / previo documentado |

## Decisiones que requieren tu criterio

<!-- Conflictos entre empleados. El Auditor no decide; expone. Si no hay, "Ninguna". -->

### Conflicto en CQ-0xx · <tema>
- **Quién pide qué:** E<a> (<rol>) pide <x>; E<b> (<rol>) pide <y>.
- **Opción A — <nombre>:** ventajas: <…>. Desventajas: <…>.
- **Opción B — <nombre>:** ventajas: <…>. Desventajas: <…>.
- **Opción intermedia:** <si existe>
- **Recomendación del Auditor:** <A | B | intermedia>, porque <…>. Es una recomendación; decides tú.

## Plan de mejoras priorizado

<!-- Orden: Crítico → Alto → Medio → Bajo. IDs CQ-### estables entre rondas. -->

### CQ-<nnn> · <título>
- **Severidad:** <Crítico | Alto | Medio | Bajo>
- **Categoría:** <Funcionalidad | Visual | Usabilidad | Seguridad | Rendimiento | Errores | Accesibilidad>
- **Tipo:** <Defecto | Ausencia crítica>
- **Estado:** <Nuevo | Persistente | Reabierto | Regresión>
- **Ubicación:** `<ruta/archivo.ext:línea>` · <componente, ruta o flujo>
- **Escenario de fallo:** <…>
- **Evidencia:** <…>
- **Reportado por:** <E2 (QA Funcional), E4 (AppSec)>
- **Ajuste de severidad:** <"sin cambios" o "Alto → Crítico: motivo">
- **Recomendación:** <corrección de raíz>
- **Esfuerzo:** <S | M | L>

## Verificación de rondas anteriores

<!-- Desde la Ronda 2. -->

| ID | Corregido en | Resultado | Verificado por |
|---|---|---|---|
| CQ-0xx | v<R-1> | Verificado / Reabierto | E<n>, E<m> |

## Veredictos del panel

| Empleado | Rol | Veredicto | Motivo |
|---|---|---|---|
| E1 | | | |

## Descartado por el Auditor

<!-- Transparencia: qué se quitó y por qué. -->

| Origen | Resumen | Motivo |
|---|---|---|
| E3-04 | <…> | Sin evidencia · Fuera de alcance · Reinsistencia de CQ-0xx · Cortafuegos · Fusionado en CQ-0xx · No reproducible |

## Cómo responder (Gate 1)

Responde en el chat, por ítem o por grupos. Nada se implementa sin tu aprobación.

```
aprobar CQ-001, CQ-002, CQ-004
aprobar todos los Críticos y Altos
rechazar CQ-006 — no aplica porque <motivo>
rechazar CQ-003 — acepto el riesgo          (obligatorio para Críticos y Altos)
modificar CQ-005 — <cómo lo quieres>
diferir CQ-007
conflicto CQ-008 — opción B
cerrar                                       (solo si el criterio de cierre se cumple)
```
