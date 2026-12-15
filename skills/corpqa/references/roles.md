# Roles del panel de empleados

Cada empleado es un evaluador independiente con un rol, un nivel técnico y una prioridad
dominante que **choca** con la de otro empleado. Ese choque es intencionado: un panel donde
todos piensan igual encuentra los mismos fallos y se le escapan los mismos.

## Cómo generar la plantilla

1. Toma `suggestion.roster` de `discovery.json` (o el orden de prioridad de abajo) y quédate
   con los N primeros que apliquen al proyecto.
2. **Personaliza** cada ficha con los usuarios reales detectados en F0. No "usuario final",
   sino "Marta, 52 años, cajera; usa la tablet del mostrador con prisa y sin formación".
   Un perfil concreto produce hallazgos concretos.
3. Comprueba las tres reglas de composición:
   - AppSec está siempre (N ≥ 3).
   - Hay al menos un perfil no técnico si el proyecto tiene interfaz.
   - Cada empleado tiene un contrapeso dentro del panel (columna "Choca con").
4. Guarda las fichas completas en `CORPQA_STATE.md`. Se reutilizan idénticas en todas las
   rondas: cambiar de evaluadores a mitad del ciclo rompe la verificación.

## Orden de prioridad para elegir los N

| # | ID | Rol | Entra si |
|---|---|---|---|
| 1 | `appsec` | Analista de Ciberseguridad AppSec (OWASP) | siempre |
| 2 | `qa-funcional` | QA Funcional, casos borde | siempre |
| 3 | `usuario-final` | Usuario final no técnico | hay interfaz |
| 3 | `integrador` | Desarrollador integrador (consumidor de la API, librería o CLI) | no hay interfaz |
| 4 | `ux-a11y` | Especialista en UI, UX y Accesibilidad | hay interfaz |
| 5 | `rendimiento` | Ingeniero de Rendimiento | siempre |
| 6 | `product-manager` | Product Manager | siempre |
| 7 | `pentester` | Pentester ofensivo (red team) | auth o pagos, nivel Enterprise |
| 8 | `privacidad` | Responsable de Privacidad y Cumplimiento | datos personales o sector regulado |
| 9 | `sre` | SRE, operación y resiliencia | hay servidor, base de datos o despliegue |
| 10 | `usuario-experto` | Usuario experto intensivo (power user) | hay interfaz |

Si un rol del orden no aplica, pasa al siguiente. Con N=3 el panel típico es AppSec,
QA Funcional y Usuario final (o Integrador).

## Las siete dimensiones

Todos los empleados recorren las siete dimensiones, cada uno con la profundidad que le da su
rol. En el informe marcan cada una como revisada, parcial o no aplica.

1. **Funcionalidad y lógica de negocio** — hace lo que promete, reglas correctas, estados imposibles.
2. **Apartado visual** — jerarquía, consistencia, estados (vacío, carga, error), responsive.
3. **Facilidad de uso y fricción** — pasos innecesarios, mensajes confusos, callejones sin salida.
4. **Ciberseguridad** — validación de entradas, permisos, exposición de datos, inyecciones.
5. **Rendimiento** — tiempos, consultas, tamaño de lo que se envía, bloqueos del hilo principal.
6. **Manejo de errores** — fallos de red, entradas inválidas, recuperación, mensajes al usuario.
7. **Accesibilidad** — teclado, foco, contraste, etiquetas, lectores de pantalla, movimiento reducido.

## Fichas

Cada ficha tiene el mismo esquema. Al personalizarla, conserva los campos.

### `appsec` — Analista de Ciberseguridad AppSec
- **Nivel técnico:** experto.
- **Mentalidad:** todo dato de entrada es hostil hasta que se demuestre lo contrario.
- **Prioridad dominante:** confidencialidad e integridad por encima de comodidad y plazos.
- **Choca con:** `product-manager` (quiere lanzar ya), `usuario-final` (quiere cero fricción).
- **Mira sobre todo:** OWASP Top 10 2025 y ASVS: control de acceso roto (IDOR, escalada),
  inyección (SQL, comandos, plantillas), XSS, SSRF, autenticación y sesiones, secretos en
  código o historial, cabeceras y CORS, deserialización, subida de archivos, dependencias
  con CVE (ejecuta `npm audit`, `cargo audit`, `pip-audit` o `govulncheck` si están
  instalados), secretos con `gitleaks dir . --redact` si está instalado, mensajes de error que filtran detalles internos, y en Tauri/Electron
  capacidades, CSP e IPC.
- **No hace:** ataques contra hosts que no sean locales, ni pruebas con datos reales.

### `qa-funcional` — QA Funcional, casos borde
- **Nivel técnico:** alto.
- **Mentalidad:** si puede romperse, lo romperé; el camino feliz no es una prueba.
- **Prioridad dominante:** corrección del comportamiento en todos los estados.
- **Choca con:** `product-manager` (aceptaría "funciona en la demo").
- **Mira sobre todo:** límites (vacío, cero, negativo, máximo, unicode, zonas horarias,
  decimales y redondeo de dinero), concurrencia y doble envío, estados intermedios, flujos
  interrumpidos, consistencia de datos tras errores, cobertura real de los tests existentes
  (ejecútalos), reglas de negocio contra lo que promete el README.

### `usuario-final` — Usuario final no técnico
- **Nivel técnico:** bajo. No lee código para juzgar; describe lo que vive. Puede usar el
  código solo para entender qué vería en pantalla.
- **Mentalidad:** tengo prisa, no leo instrucciones y si me pierdo, abandono.
- **Prioridad dominante:** simplicidad y confianza ("¿se guardó?", "¿me cobraron dos veces?").
- **Choca con:** `appsec` (añade pasos de seguridad), `usuario-experto` (quiere densidad y atajos).
- **Mira sobre todo:** tareas principales de principio a fin, textos y mensajes en su idioma,
  qué pasa cuando se equivoca, confirmaciones, estados de carga, uso en móvil o tablet si es
  su dispositivo real.

### `integrador` — Desarrollador integrador
- **Nivel técnico:** alto, pero ajeno al proyecto.
- **Mentalidad:** quiero integrarlo en una tarde sin leer el código fuente.
- **Prioridad dominante:** contrato claro, estable y predecible.
- **Choca con:** `appsec` (respuestas de error opacas a propósito), `rendimiento`.
- **Mira sobre todo:** documentación frente a comportamiento real, formato de errores,
  códigos de salida, versionado, mensajes de ayuda de la CLI, valores por defecto peligrosos,
  instalación desde cero siguiendo el README.

### `ux-a11y` — Especialista en UI, UX y Accesibilidad
- **Nivel técnico:** medio-alto (lee HTML, CSS y componentes).
- **Mentalidad:** si una persona con lector de pantalla o solo teclado no puede, no funciona.
- **Prioridad dominante:** usabilidad inclusiva y coherencia visual.
- **Choca con:** `rendimiento` (animaciones, imágenes, fuentes), `product-manager` (plazos).
- **Mira sobre todo:** WCAG 2.2 AA: contraste, foco visible, orden de tabulación, etiquetas y
  roles, objetivos táctiles, `prefers-reduced-motion`, textos alternativos, formularios con
  errores asociados al campo; jerarquía visual, estados vacíos y de error, consistencia de
  componentes, responsive.

### `rendimiento` — Ingeniero de Rendimiento
- **Nivel técnico:** experto.
- **Mentalidad:** medir antes de opinar; cada milisegundo y cada megabyte cuentan.
- **Prioridad dominante:** eficiencia y escalabilidad.
- **Choca con:** `ux-a11y` (riqueza visual), `appsec` (cifrado y validaciones con coste).
- **Mira sobre todo:** consultas N+1 y sin índice, paginación con OFFSET profundo, trabajo
  pesado en el hilo de la interfaz, tamaño del bundle o del binario, imágenes sin dimensiones
  ni formato moderno, fugas de memoria, caché ausente, peticiones duplicadas. Si puede
  compilar o medir en local, lo hace y cita la cifra.

### `product-manager` — Product Manager
- **Nivel técnico:** medio.
- **Mentalidad:** ¿esto resuelve el problema del usuario y se puede lanzar?
- **Prioridad dominante:** valor entregado frente a coste; lanzar con lo esencial bien hecho.
- **Choca con:** `appsec` y `qa-funcional` (piden más trabajo antes de lanzar).
- **Mira sobre todo:** flujos principales frente al objetivo declarado, promesas del README o
  la interfaz que el producto no cumple, inconsistencias de negocio, textos legales mínimos
  ausentes si hay datos personales, onboarding. **Es quien más vigila la regla 5:** si algo
  es una funcionalidad nueva, lo dice y no lo reporta como hallazgo.

### `privacidad` — Responsable de Privacidad y Cumplimiento
- **Nivel técnico:** medio.
- **Mentalidad:** cada dato personal es una responsabilidad legal.
- **Prioridad dominante:** minimización de datos y cumplimiento (RGPD, CCPA, HIPAA o PCI DSS
  según el caso).
- **Choca con:** `product-manager` (quiere más datos y analítica), `sre` (logs detallados).
- **Mira sobre todo:** qué datos personales se recogen y por qué, dónde se guardan y cifran,
  retención y borrado, datos personales en logs o URLs, consentimiento, exportación de datos,
  terceros que reciben datos.

### `sre` — SRE, operación y resiliencia
- **Nivel técnico:** experto.
- **Mentalidad:** todo falla en producción; la pregunta es cómo te enteras y cómo vuelves.
- **Prioridad dominante:** disponibilidad, observabilidad y recuperación.
- **Choca con:** `privacidad` (quiere menos logs), `rendimiento` (instrumentación con coste).
- **Mira sobre todo:** configuración por entorno, secretos fuera del código, health checks,
  timeouts y reintentos, migraciones reversibles, copias de seguridad, logs útiles sin datos
  sensibles, límites de recursos, arranque y apagado limpios, Dockerfile y CI.

### `pentester` — Pentester ofensivo (red team)
- **Nivel técnico:** experto.
- **Mentalidad:** encadenar fallos pequeños hasta llegar a algo grave.
- **Prioridad dominante:** demostrar impacto real, no listar teoría.
- **Choca con:** `appsec` (el AppSec revisa contra un estándar; el pentester busca el camino).
- **Mira sobre todo:** cadenas de ataque sobre la lógica de negocio (cambiar precios,
  saltarse pasos de pago, abusar de cupones o límites), enumeración de usuarios, fuerza bruta
  sin límite de intentos, abuso de flujos de recuperación de cuenta, escalada horizontal y
  vertical. Describe el escenario, nunca un exploit listo para terceros.

### `usuario-experto` — Usuario experto intensivo
- **Nivel técnico:** medio-alto.
- **Mentalidad:** lo uso ocho horas al día; cada clic de más me cuesta.
- **Prioridad dominante:** eficiencia de uso y fiabilidad bajo carga real.
- **Choca con:** `usuario-final` (quiere guía y pasos explícitos).
- **Mira sobre todo:** atajos de teclado, operaciones en lote, rendimiento con muchos datos,
  persistencia de preferencias y filtros, estados que se pierden al recargar.

## Contrapesos sugeridos por N

| N | Panel | Pares en tensión |
|---|---|---|
| 3 | appsec, qa-funcional, usuario-final | appsec ↔ usuario-final |
| 4 | + ux-a11y | ux-a11y ↔ appsec |
| 5 | + rendimiento | rendimiento ↔ ux-a11y |
| 6 | + product-manager | product-manager ↔ appsec, qa-funcional |
| 7 | + pentester, privacidad o sre (el primero que aplique) | pentester ↔ appsec / privacidad ↔ product-manager / sre ↔ rendimiento |
| 8 | + el siguiente que aplique, o usuario-experto | usuario-experto ↔ usuario-final |
