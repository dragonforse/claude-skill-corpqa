# IMPLEMENTACION_v<R> · <proyecto>

- **Ronda:** <R>
- **Fecha:** AAAA-MM-DD
- **Ítems aprobados:** <n> · **aplicados:** <n> · **no aplicados:** <n>

## Cambios por ítem

### CQ-001 · <título>
- **Causa raíz:** <por qué ocurría, en una o dos frases>
- **Corrección:** <qué se cambió y por qué así>
- **Archivos:** `<ruta>` · `<ruta>`
- **Test:** <test añadido o actualizado, o "no aplica: motivo">
- **Cómo verificarlo:** <comando o pasos manuales>

## Validación local

| Comando | Línea base | Después | Lectura |
|---|---|---|---|
| `<build>` | ✅ | ✅ | sin cambios |
| `<test>` | ❌ 2 fallos | ✅ | CQ-004 corrigió los 2 fallos previos |
| `<lint>` | ✅ | ✅ | |

<!-- Si algo pasó de ✅ a ❌, es una regresión y se corrige antes de entregar este resumen. -->

## No aplicado

| ID | Motivo | Qué hace falta |
|---|---|---|
| CQ-0xx | <exige dependencia nueva / migración / decisión> | <pregunta concreta para el usuario> |

## Lo que debes saber

- <acciones manuales del usuario: rotar un secreto, ejecutar una migración, revisar un cambio visual>
- **Observado durante la implementación** (para la siguiente ronda, no se tocó): <…>

## Gate 2

¿Autorizas una nueva ronda de pruebas con estos cambios? Responde "sí", pide ajustes
("ajusta CQ-004: …") o "parar" para cerrar sin release.
