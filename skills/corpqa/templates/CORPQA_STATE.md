# CORPQA_STATE

> Memoria de corpQA entre rondas. La mantiene el Auditor; es la fuente de verdad del ciclo.
> Si la editas a mano, avisa a corpQA en tu siguiente mensaje.
> Contiene información de vulnerabilidades: no la publiques.

## Sesión

- **Estado actual:** F0_CONFIG
- **Ronda:** 1
- **Informe vigente:** —
- **Nivel de exigencia:** Producción estándar
- **Empleados (N):** 5
- **Proyecto:** <nombre>
- **Objetivo (congelado):** <una frase, en términos del usuario>
- **Alcance congelado:** <funciones existentes al iniciar la auditoría>
- **Usuarios reales:** <perfil y condiciones de uso>
- **Validación local:** `<build>` · `<typecheck>` · `<lint>` · `<test>`
- **Línea base de validación:** <qué pasaba y qué fallaba antes de tocar nada>
- **.corpqa/ en .gitignore:** sí
- **Última actualización:** AAAA-MM-DD

## Plantilla de empleados

Fichas fijas para todo el ciclo. No se cambian entre rondas salvo que el usuario lo pida.

| ID | Rol | Persona | Nivel técnico | Prioridad dominante | Choca con |
|---|---|---|---|---|---|
| E1 | <rol> | <persona concreta> | <bajo/medio/alto/experto> | <prioridad> | E<n> |

### E1 · <rol>

<ficha completa personalizada, copiada de references/roles.md y adaptada al proyecto>

## Corregido

| ID | Severidad | Título | Ubicación | Ronda corregido | Verificado en ronda |
|---|---|---|---|---|---|

## Pendiente

Estado: Nuevo · Persistente · Reabierto · Regresión. Motivo: por decidir en Gate 1 (vR) ·
aprobado, por implementar · diferido · conflicto sin decidir · no aplicado (ver IMPLEMENTACION_vR).

| ID | Severidad | Título | Ubicación | Estado | Motivo | Desde ronda |
|---|---|---|---|---|---|---|

## Rechazado por el usuario

Ningún empleado puede volver a proponer estos ítems. "Riesgo aceptado" es obligatorio en
Críticos y Altos.

| ID | Severidad | Título | Ubicación | Categoría | Ronda | Riesgo aceptado | Motivo del usuario |
|---|---|---|---|---|---|---|---|

## Decisiones del usuario

| Ronda | Ítem | Decisión | Texto del usuario |
|---|---|---|---|

## Historial de transiciones

| Fecha | De | A | Disparador |
|---|---|---|---|
| AAAA-MM-DD | — | F0_CONFIG | /corpqa |
