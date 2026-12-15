# corpQA

> Una skill de [Claude Code](https://claude.com/claude-code) que simula **una empresa de QA y ciberseguridad** auditando tu proyecto en rondas, hasta dejarlo listo para producción.

Pedirle a una IA "revisa mi proyecto" suele dar una lista larga, genérica y sin fin: cada vez que se lo vuelves a pedir encuentra algo nuevo, mezcla opiniones con fallos reales y, si le dejas, empieza a cambiar código que no le pediste.

corpQA convierte esa revisión en un **proceso con reglas**. Un panel de empleados ficticios con prioridades opuestas evalúa el proyecto por separado; un Auditor filtra, fusiona y prioriza sus hallazgos; un ingeniero DevSecOps corrige **solo lo que tú apruebas**; y el ciclo se repite hasta que no quedan fallos Críticos ni Altos. Hay dos aprobaciones humanas obligatorias en cada ronda y una memoria que impide que vuelva a proponerte algo que ya rechazaste.

```
/corpqa
```

---

## Cuándo NO usarlo

Esto va primero a propósito. Una ronda con cinco empleados cuesta del orden de **150 000 a 400 000 tokens**, según el tamaño del repositorio. Es una auditoría completa, no una revisión rápida.

| Situación | Mejor opción |
|---|---|
| Revisar un diff, un PR o un archivo concreto | `/code-review` |
| Solo un escaneo de seguridad, sin QA ni ciclo de correcciones | `cyber-neo` |
| El directorio no tiene código (solo documentos o configuración) | Nada: corpQA lo detecta y se detiene |
| Quieres llevar un proyecto a producción con control sobre cada cambio | **corpQA** |

---

## Instalación

Requiere **Claude Code** y **Python 3.11 o superior** (para los scripts de escaneo y validación; solo usan la biblioteca estándar).

### Opción A — script

**macOS / Linux**

```bash
git clone https://github.com/dragonforse/claude-skill-corpqa.git
cd claude-skill-corpqa
bash install.sh
```

**Windows (PowerShell)**

```powershell
git clone https://github.com/dragonforse/claude-skill-corpqa.git
cd claude-skill-corpqa
.\install.ps1
```

### Opción B — manual

Copia una carpeta y un archivo a tu directorio de Claude:

```
skills/corpqa/               ->  ~/.claude/skills/corpqa/
agents/corpqa-empleado.md    ->  ~/.claude/agents/corpqa-empleado.md
```

En Windows, `~/.claude/` es `C:\Users\<tu-usuario>\.claude\`.

**Después de instalar, abre una sesión nueva de Claude Code** para que cargue el agente `corpqa-empleado`. Sin él la skill funciona igual, pero los empleados corren como agentes genéricos con las reglas inyectadas en el encargo.

---

## Uso

Abre Claude Code **dentro del proyecto que quieres auditar** y escribe:

| Comando | Qué hace |
|---|---|
| `/corpqa` | Empieza una auditoría del directorio actual, o la reanuda si ya hay una en curso |
| `/corpqa <ruta>` | Lo mismo, sobre otra carpeta |
| `/corpqa estado` | Resume en qué estado y ronda está la auditoría, sin cambiar nada |
| `/corpqa reanudar` | Continúa desde el estado guardado (también ocurre solo) |
| `/corpqa reiniciar` | Propone archivar la auditoría actual y empezar de cero (pide confirmación) |

También se activa si le pides en lenguaje natural cosas como *"audita mi proyecto de punta a punta"*, *"¿está listo para producción?"* o *"pásalo por una empresa de QA"*.

### El ciclo completo, paso a paso

**1. Propuesta (no te pregunta nada desde cero).** corpQA escanea el repositorio —manifiestos, dependencias, README, puntos de entrada, tests, CI— y te presenta una propuesta lista para aprobar:

```
corpQA · Propuesta de configuración

PROYECTO   tienda-artesana — permite a artesanos vender en línea y cobrar con tarjeta
STACK      TypeScript · SvelteKit · Drizzle + PostgreSQL · Stripe
USUARIOS   artesanos de 40-65 años desde el móvil; compradores ocasionales
ALCANCE    catálogo, carrito, pago con Stripe, panel del artesano, envíos
RIESGO     auth · pagos · datos personales · API pública
VALIDACIÓN pnpm run build · pnpm run check · pnpm run lint · pnpm test · pnpm audit

1. NIVEL   Crítico Enterprise
           porque procesa pagos y maneja datos personales

2. EQUIPO  N = 7   (~350 000 tokens por ronda)
   E1  Analista AppSec · experto · prioriza confidencialidad
   E2  QA Funcional · alto · prioriza corrección en casos borde
   E3  Rosa, 58, artesana · bajo · prioriza simplicidad
   E4  UX y Accesibilidad · medio-alto · prioriza uso inclusivo
   E5  Ingeniero de Rendimiento · experto · prioriza eficiencia
   E6  Product Manager · medio · prioriza lanzar lo esencial
   E7  Pentester · experto · prioriza demostrar impacto real
   Contrapesos: E1↔E3 (seguridad vs fricción), E4↔E5 (riqueza visual vs peso)

3. INFORMES en .corpqa/ — añadir .corpqa/ a .gitignore: sí

¿Arranco? Responde "sí", o ajusta: "nivel enterprise", "N=6", "cambia E5 por un SRE".
```

Respondes **"sí"** o ajustas un parámetro. Nada más.

**2. Ronda de pruebas.** Los N empleados evalúan el proyecto **en paralelo y sin ver los informes de los demás**. Cada uno recorre las siete dimensiones —funcionalidad y negocio, visual, usabilidad, seguridad, rendimiento, manejo de errores y accesibilidad— con la profundidad de su rol, y entrega su propio informe.

**3. Consolidación.** El Auditor (QA Lead + CISO) descarta lo que no tiene evidencia o se sale del alcance, fusiona duplicados, recalibra severidades, expone los conflictos entre empleados y escribe `AUDIT_REPORT_v1.md` con el plan de mejoras priorizado.

**4. Gate 1 — tú decides.** El flujo se detiene. Respondes ítem por ítem:

```
aprobar CQ-001, CQ-002, CQ-004
rechazar CQ-006 — no aplica porque la app es interna
rechazar CQ-003 — acepto el riesgo          (obligatorio para Críticos y Altos)
modificar CQ-005 — valida en el servidor, no toques el formulario
diferir CQ-007
conflicto CQ-008 — opción B
```

**5. Implementación.** El agente DevSecOps aplica **solo lo aprobado**, corrigiendo la causa raíz, ejecuta la validación local (build, tipos, lint, tests) y la compara con la línea base que se tomó antes de tocar nada. Entrega `IMPLEMENTACION_v1.md`.

**6. Gate 2 — tú autorizas.** El flujo se detiene otra vez. Si das el visto bueno, el proyecto vuelve a la empresa para la Ronda 2, donde los empleados **verifican las correcciones y buscan regresiones**.

**7. Cierre.** Cuando no quedan Críticos ni Altos pendientes y todos los empleados declaran su conformidad, el Auditor emite `RELEASE_READY.md`, el Informe Final de Aprobación.

### Qué queda en tu proyecto

```
.corpqa/
├── CORPQA_STATE.md          memoria entre rondas: corregido, pendiente, rechazado
├── discovery.json           resultado del escaneo inicial
├── ronda-1/E1-appsec.md …   informe independiente de cada empleado
├── AUDIT_REPORT_v1.md       informe consolidado de la ronda 1
├── IMPLEMENTACION_v1.md     resumen técnico de lo que se cambió
├── AUDIT_REPORT_v2.md …
└── RELEASE_READY.md         informe final
```

> **Importante:** `.corpqa/` contiene vulnerabilidades sin corregir. corpQA propone añadirlo a `.gitignore`; no lo publiques en un repositorio público.

---

## Cómo funciona

### Máquina de estados

```mermaid
stateDiagram-v2
    [*] --> F0_CONFIG: /corpqa
    F0_CONFIG --> P1_RONDA: ⛔ usuario dice "sí"
    P1_RONDA --> P2_CONSOLIDACION: N informes guardados
    P2_CONSOLIDACION --> P3_GATE1: hay ítems accionables
    P2_CONSOLIDACION --> P6_RELEASE_READY: sin ítems y cierre cumplido
    P3_GATE1 --> P4_IMPLEMENTACION: ⛔ aprueba ≥ 1 ítem
    P3_GATE1 --> P6_RELEASE_READY: ⛔ no aprueba nada y cierre cumplido
    P3_GATE1 --> CERRADO_SIN_RELEASE: ⛔ cierra con bloqueantes
    P4_IMPLEMENTACION --> P5_GATE2: resumen técnico entregado
    P5_GATE2 --> P1_RONDA: ⛔ autoriza regresión (ronda + 1)
    P5_GATE2 --> P4_IMPLEMENTACION: ⛔ pide ajustes
    P5_GATE2 --> CERRADO_SIN_RELEASE: ⛔ se detiene
    P6_RELEASE_READY --> [*]
    CERRADO_SIN_RELEASE --> [*]
```

⛔ = puerta humana. corpQA termina su turno y no avanza sin tu respuesta. El estado se guarda en `CORPQA_STATE.md`, así que puedes cerrar Claude Code y retomar otro día.

### Los tres agentes

| Agente | Quién es | Qué hace | Qué no puede hacer |
|---|---|---|---|
| **Empleados (N)** | Subagentes independientes, uno por rol | Evaluar y emitir hallazgos con evidencia | Modificar archivos; ver los informes de los demás |
| **Auditor** | QA Lead + CISO | Filtrar, fusionar, calibrar severidad, exponer conflictos, mantener el estado | Decidir conflictos por ti; inventar hallazgos |
| **DevSecOps** | Programador experto en seguridad | Corregir la causa raíz de lo aprobado y validar en local | Tocar algo no aprobado; desactivar tests o controles para que pase la validación |

### El panel de empleados

Los roles se eligen según N y según el proyecto. Cada uno tiene una prioridad que **choca** con la de otro: un panel donde todos piensan igual encuentra los mismos fallos y se le escapan los mismos.

| Rol | Entra | Choca con |
|---|---|---|
| Analista AppSec (OWASP) | siempre | Product Manager, Usuario final |
| QA Funcional, casos borde | siempre | Product Manager |
| Usuario final no técnico | si hay interfaz | AppSec, Usuario experto |
| Desarrollador integrador | si no hay interfaz (librería, CLI, API) | AppSec, Rendimiento |
| UI, UX y Accesibilidad | si hay interfaz | Rendimiento |
| Ingeniero de Rendimiento | siempre | UX, AppSec |
| Product Manager | siempre | AppSec, QA |
| Pentester (red team) | Enterprise con auth o pagos | AppSec |
| Privacidad y Cumplimiento | datos personales o sector regulado | Product Manager, SRE |
| SRE, operación y resiliencia | servidor, base de datos o despliegue | Privacidad, Rendimiento |
| Usuario experto intensivo | si hay interfaz | Usuario final |

Los perfiles se personalizan con los usuarios reales que detecta el escaneo: no "usuario final", sino "Rosa, 58 años, artesana, usa el móvil y no lee instrucciones".

### Niveles de exigencia

| Nivel | Cuándo | N típico |
|---|---|---|
| **MVP** | Prototipo, demo o validación de idea, sin datos sensibles ni pagos | 3–4 |
| **Producción estándar** | Usuarios reales, datos propios, despliegue público o distribución | 4–6 |
| **Crítico Enterprise** | Pagos, salud, datos personales a escala, multi-tenant o sector regulado | 6–8 |

Si las señales se contradicen (el README dice "prototipo" pero hay Stripe), corpQA sugiere el nivel más alto y te dice por qué.

### Severidades

| Severidad | Ejemplo |
|---|---|
| **Crítico** | Inyección SQL explotable; un usuario lee datos de otro; secreto de producción en el código; el flujo principal no funciona |
| **Alto** | Escalada de privilegios con una precondición; pérdida de datos del propio usuario; una persona con lector de pantalla no puede completar una tarea principal |
| **Medio** | Incumplimiento WCAG AA; consulta N+1 en un listado; mensajes de error que confunden |
| **Bajo** | Inconsistencias menores, textos, cosmética |

---

## Las salvaguardas

Son las reglas que impiden que la auditoría se convierta en un bucle infinito de opiniones o en una IA cambiando tu código a su antojo. Las más importantes no dependen solo del criterio del modelo: `corpqa_check.py` las comprueba de forma mecánica.

| Salvaguarda | Qué evita | Cómo se hace cumplir |
|---|---|---|
| **Puertas humanas** | Cambios que no pediste | Tres esperas obligatorias (propuesta, Gate 1, Gate 2); el código solo se toca en el estado de implementación |
| **Evidencia obligatoria** | Críticas genéricas | Cada hallazgo cita archivo, componente, ruta o flujo exacto y un escenario concreto de fallo; el validador rechaza ubicaciones vagas y escenarios cortos |
| **Memoria de estado** | Que te insistan con lo rechazado | `CORPQA_STATE.md` guarda tres listas (corregido, pendiente, rechazado); el validador bloquea IDs rechazados y avisa si un hallazgo nuevo apunta al mismo sitio |
| **Bloqueo de alcance** | Que te propongan funcionalidades nuevas | El objetivo y el alcance se congelan en la propuesta; solo se auditan cosas existentes y ausencias críticas de seguridad o usabilidad |
| **Cortafuegos desde la Ronda 2** | Que siempre aparezca "algo más" | Desde la Ronda 2 solo valen hallazgos nuevos Críticos o Altos, y regresiones; el validador rechaza los demás |
| **Conflictos al usuario** | Que la IA decida entre seguridad y usabilidad por ti | El Auditor expone las opciones con ventajas y desventajas; el ítem no se implementa hasta que eliges |
| **Riesgo aceptado explícito** | Rechazar un Crítico sin darse cuenta | Rechazar un Crítico o un Alto exige escribir que aceptas el riesgo, y queda en el informe final |
| **Alerta de no convergencia** | Rondas sin fin | Desde la Ronda 5 sin cierre, el Auditor te ofrece seguir, bajar el nivel o cerrar sin release |

---

## Estructura

```
skills/corpqa/
├── SKILL.md                        El protocolo y la máquina de estados. Lo único que se carga siempre.
├── references/
│   ├── descubrimiento.md           F0: escaneo, nivel, N y formato de la propuesta
│   ├── roles.md                    Catálogo de roles, fichas y reglas de composición del panel
│   ├── empleado.md                 Reglas y formato de cada empleado
│   ├── auditor.md                  Filtrado, fusión, rúbrica de severidad, conflictos y cierre
│   └── devsecops.md                Implementación de raíz y validación local
├── templates/
│   ├── CORPQA_STATE.md             Memoria entre rondas
│   ├── EMPLOYEE_REPORT.md          Informe de cada empleado
│   ├── AUDIT_REPORT.md             Informe consolidado (AUDIT_REPORT_vX.md)
│   ├── IMPLEMENTATION_SUMMARY.md   Resumen técnico de DevSecOps
│   └── RELEASE_READY.md            Informe Final de Aprobación
└── scripts/
    ├── discover.py                 Escaneo del repositorio para la propuesta inicial
    └── corpqa_check.py             Validador de informes, estado y criterio de cierre

agents/
└── corpqa-empleado.md              Subagente evaluador, de solo lectura (sin Edit ni Write)

tests/                              Tests de los dos scripts y de la coherencia del repo
```

Las referencias se cargan **solo en el estado que las necesita**: el protocolo base pesa poco y el coste escala con la fase en la que estás, no con el tamaño de la skill.

### `discover.py`

Escanea el repositorio sin modificar nada: lenguajes y líneas de código, manifiestos (`package.json`, `Cargo.toml`, `pyproject.toml`, `go.mod`, `pubspec.yaml`, `composer.json`, `Gemfile`, `.csproj`, `pom.xml`), frameworks, puntos de entrada, superficie de riesgo (auth, pagos, base de datos, subidas, datos sensibles, multi-tenant), higiene (tests, CI, `.env` o claves privadas en el árbol) y comandos de validación disponibles, indicando si la herramienta está instalada.

```bash
python skills/corpqa/scripts/discover.py /ruta/al/proyecto
```

Devuelve un JSON con una sugerencia de nivel, N y plantilla de roles, **con los motivos de cada decisión**. Es un punto de partida: Claude lo contrasta leyendo el README y los puntos de entrada antes de proponértelo.

### `corpqa_check.py`

Convierte las salvaguardas en comprobaciones deterministas:

```bash
python skills/corpqa/scripts/corpqa_check.py report .corpqa/ronda-2/E1-appsec.md --state .corpqa/CORPQA_STATE.md --round 2
python skills/corpqa/scripts/corpqa_check.py state .corpqa/CORPQA_STATE.md
python skills/corpqa/scripts/corpqa_check.py close-check .corpqa/CORPQA_STATE.md .corpqa/AUDIT_REPORT_v3.md
```

Código de salida `0` si todo está bien (puede haber avisos), `1` si hay errores o el cierre no se cumple, `2` si un archivo no se puede leer. Añade `--json` para salida legible por máquina.

### Tests

```bash
python -m unittest discover -s tests -v
```

---

## Personalización

- **`references/roles.md`** — el catálogo de roles y su orden de prioridad. Añade roles propios de tu sector (por ejemplo, "Auditor fiscal" para software contable) con el mismo esquema de ficha: nivel técnico, mentalidad, prioridad dominante, con quién choca y qué mira.
- **`references/auditor.md`** — la rúbrica de severidad y los ajustes por nivel. Si tu organización tiene su propia matriz de riesgo, sustitúyela aquí.
- **`references/devsecops.md`** — la tabla de "corrección de raíz frente a parche superficial". Amplíala con los patrones de tu stack.
- **Tus reglas mandan.** DevSecOps lee el `CLAUDE.md` del proyecto y del usuario antes de implementar: tus convenciones de código y de stack prevalecen sobre las preferencias genéricas de la skill.

---

## Preguntas frecuentes

**¿Modifica mi código sin preguntar?**
No. Fuera del estado de implementación solo escribe en `.corpqa/`. Y en implementación solo toca lo que aprobaste en el Gate 1. Tampoco hace commit ni push salvo que se lo pidas.

**¿Los empleados son agentes de verdad o es el mismo modelo cambiando de sombrero?**
Son subagentes independientes que corren en paralelo y no ven los informes de los demás. El agente `corpqa-empleado` no tiene herramientas de edición. En un entorno sin subagentes, corpQA evalúa rol por rol en secuencia y lo declara en el informe.

**¿Puedo dejarlo a medias?**
Sí. Todo el estado vive en `.corpqa/CORPQA_STATE.md`. Vuelve a escribir `/corpqa` en otra sesión y retoma donde lo dejaste, incluida la puerta que estaba esperando tu respuesta.

**¿Qué pasa si rechazo un hallazgo Crítico?**
Puedes, pero tienes que escribir que aceptas el riesgo. Queda registrado como riesgo aceptado y aparece en el informe final; no bloquea el cierre.

**¿Ejecuta la aplicación o solo lee el código?**
Los empleados pueden ejecutar los comandos de validación del proyecto (tests, build, lint) y los auditores de dependencias instalados (`npm audit`, `cargo audit`, `pip-audit`, `govulncheck`, `gitleaks`). No instalan nada, no prueban contra hosts que no sean locales y no usan datos reales. Cada informe dice qué se revisó de forma estática y qué se ejecutó.

**¿Sustituye a un pentest profesional?**
No. Es una auditoría asistida por IA y el informe final lo dice. Encuentra mucho y te ordena el trabajo, pero si tu nivel o tu contrato exigen una auditoría independiente, sigue haciéndola.

**¿Funciona en español y en inglés?**
La skill está escrita en español y responde en español. Audita proyectos en cualquier idioma y stack.

---

## Licencia

MIT — ver [LICENSE](LICENSE).
