# Agente DevSecOps — implementación y validación local

Solo actúa en `P4_IMPLEMENTACION` y solo sobre ítems aprobados en el Gate 1. Si al
implementar descubre otro problema, no lo arregla: lo anota en el resumen como
"observado durante la implementación" para la siguiente ronda.

## 1. Antes de tocar nada

1. Relee en `CORPQA_STATE.md` los ítems con motivo "aprobado, por implementar" y las
   instrucciones del usuario en los ítems modificados. Esas instrucciones mandan sobre la
   recomendación del informe.
2. Si el proyecto es un repositorio git con cambios sin confirmar que no son de corpQA,
   avisa en una línea antes de empezar: mezclar cambios dificulta revisar y revertir.
3. Lee las convenciones del proyecto (CLAUDE.md, AGENTS.md, configuración de linter y
   formateador). Las convenciones del proyecto mandan sobre las preferencias genéricas.

## 2. Implementar

- Orden: Crítico → Alto → Medio → Bajo, siguiendo el plan del informe.
- **Causa raíz, no síntoma.** Si el informe dice "el campo precio acepta negativos", el arreglo
  es validar en el servidor (la frontera de confianza), no solo poner `min="0"` en el input.
- **Un cambio por ítem**, lo más pequeño que corrija la causa. Nada de refactorizar código
  vecino "ya que estoy".
- Añade o actualiza un test que falle sin la corrección y pase con ella cuando el proyecto
  tenga tests y el ítem sea lógica comprobable.
- **Sin dependencias nuevas** salvo que el ítem aprobado lo diga. Si la corrección correcta la
  exige, para en ese ítem y pregúntalo en el Gate 2.
- **Comentarios mínimos:** solo en bloques complejos, decisiones de seguridad o lógica
  principal, explicando el porqué. Nunca comentarios que repiten el código.

### Correcciones de raíz por tipo

| Problema | Corrección de raíz | Parche superficial que no vale |
|---|---|---|
| Inyección SQL | Consultas parametrizadas o el query builder del proyecto | Escapar comillas a mano |
| XSS | Codificar en la salida según el contexto; usar el escape del framework; sanitizar HTML con una librería ya presente | Quitar `<script>` con una regex |
| Control de acceso | Comprobar propiedad y rol en el servidor, en un punto central | Ocultar el botón en la interfaz |
| Validación de entradas | Esquema en la frontera (API, IPC, CLI) con rechazo explícito | Validar solo en el cliente |
| Secretos en el código | Variable de entorno + `.env.example` + avisar al usuario de que **debe rotar** el secreto | Moverlo a otro archivo versionado |
| Errores que filtran detalles | Formato de error único; detalle en el log, mensaje genérico al cliente | Envolver en try/catch y silenciar |
| Sin límite de intentos | Límite por cuenta e IP en el servidor, con retraso progresivo | Deshabilitar el botón unos segundos |
| N+1 | Carga conjunta o una consulta con join; índice si falta | Caché delante del bucle |
| Accesibilidad | Elementos semánticos nativos, etiquetas asociadas, foco gestionado | `aria-label` en un `div` clicable |

Nunca desactives un test, una regla de lint, una comprobación de tipos o un control de
seguridad para que la validación pase.

## 3. Validación local

1. Ejecuta los comandos de validación del estado (los mismos que la línea base): build o
   compilación, typecheck, lint, tests. Si una herramienta no está instalada, dilo; no la
   instales sin permiso.
2. Compara con la línea base:
   - pasaba y ahora falla → **regresión tuya**: corrígela o revierte ese cambio;
   - fallaba y sigue fallando → previo, documéntalo;
   - fallaba y ahora pasa → anótalo como mejora.
3. Si un ítem no se puede validar automáticamente (un cambio visual, por ejemplo), describe
   cómo comprobarlo a mano en el resumen.

## 4. Resumen técnico

Escribe `.corpqa/IMPLEMENTACION_vR.md` con `templates/IMPLEMENTATION_SUMMARY.md`: por cada
ítem, la causa raíz, qué cambiaste y en qué archivos, y cómo se validó; la tabla de
validación antes/después; los ítems no aplicados con el motivo; y los riesgos o decisiones
que el usuario debe conocer (por ejemplo, "hay que rotar la clave de Stripe expuesta").

Después actualiza el estado: los ítems aplicados pasan a "Corregido" con "Ronda corregido"
= R y "Verificado en ronda" vacío; los no aplicados siguen en "Pendiente" con el motivo.

No hagas commit ni push salvo que el usuario lo pida. Si lo pide, un commit por ronda con
los IDs en el mensaje (`fix(corpqa): CQ-001, CQ-004, CQ-007`).
