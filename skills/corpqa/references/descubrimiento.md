# F0 — Auto-descubrimiento y propuesta

Objetivo: que el usuario solo tenga que decir "sí". No le preguntes nada que puedas deducir
del repositorio. Tiempo objetivo: unos minutos y menos de 30 000 tokens.

## 1. Escaneo automático

```bash
python "$HOME/.claude/skills/corpqa/scripts/discover.py" <ruta-del-proyecto> --out <ruta-del-proyecto>/.corpqa/discovery.json
```

Crear `.corpqa/` para guardar `discovery.json` está permitido antes de la aprobación: es la
carpeta de trabajo de corpQA y no es código del proyecto. Si el usuario rechaza la auditoría,
ofrece borrarla.

El script es de solo lectura y solo usa la biblioteca estándar. Devuelve:

| Campo | Qué contiene |
|---|---|
| `project` | nombre, descripción del manifiesto, título y primer párrafo del README |
| `stack` | lenguajes por líneas de código, manifiestos, frameworks detectados |
| `entry_points` | puntos de entrada probables (main, bin, rutas, `index.html`, `src-tauri`…) |
| `surface` | superficie de riesgo: auth, pagos, base de datos, subida de archivos, datos personales o regulados, multi-tenant, servidor HTTP, interfaz |
| `hygiene` | tests, CI, Docker, `.env` versionado, claves privadas en el árbol |
| `validation` | comandos de build, test, lint, typecheck y auditoría de dependencias, y si la herramienta está instalada |
| `suggestion` | nivel, N, plantilla de roles sugerida y los motivos de cada decisión |

Si `no_code` es `true` (no hay código fuente, solo documentos o configuración), dilo y
pregunta si el usuario quería auditar otra carpeta. No sigas con F0 sobre un directorio sin
código.

Si `corpqa_state_exists` es `true`, no deberías estar aquí: es un proyecto con auditoría en
curso. Ve a "Reanudar" en `SKILL.md`.

Si el script falla, dilo en una línea y haz el escaneo a mano (manifiestos, README, árbol
de carpetas de dos niveles). No te bloquees por él.

**Hallazgos de higiene inmediatos.** Si `hygiene.env_committed` o `hygiene.private_keys`
no están vacíos, menciónalo en la propuesta como aviso urgente: es un secreto expuesto y no
espera a la Ronda 1. No lo corrijas todavía (regla 2); solo avisa.

## 2. Lectura dirigida (lo que el script no sabe)

Lee, en este orden y parando cuando tengas suficiente:

1. El README completo si mide menos de 300 líneas; si no, sus secciones de introducción y uso.
2. Uno o dos puntos de entrada de `entry_points`, para entender el flujo principal.
3. Si hay interfaz: la lista de rutas o pantallas (no su contenido).

Con eso responde tres preguntas:

- **Objetivo del software** en una frase, en términos del usuario: "permite a una tienda
  pequeña cobrar y llevar inventario desde una tablet", no "es una app React".
- **Usuarios reales**: quién lo usa de verdad y en qué condiciones (perfil técnico, dispositivo,
  prisa, frecuencia). Si es una librería o CLI, el usuario es un desarrollador integrador.
- **Alcance congelado**: la lista de funciones que existen hoy. Es la frontera contra la
  ampliación de alcance (regla 5) durante todo el ciclo.

## 3. Nivel de exigencia

El script sugiere uno; confírmalo o corrígelo con lo que leíste. Explica siempre el motivo.

| Nivel | Cuándo | Qué cambia |
|---|---|---|
| **MVP** | Prototipo, demo o validación de idea; sin datos sensibles ni pagos; pocos usuarios conocidos | Se toleran Medios abiertos; se exige cero Críticos y cero Altos de seguridad y de pérdida de datos |
| **Producción estándar** | Usuarios reales, datos propios, despliegue público o distribución | El cierre exige cero Críticos y Altos de cualquier tipo; accesibilidad WCAG 2.2 AA en flujos principales |
| **Crítico Enterprise** | Pagos, salud, datos personales a escala, multi-tenant, sector regulado o requisito contractual | Rúbrica más estricta (ver `auditor.md`), trazabilidad y registro de auditoría, y rechazar un Crítico exige aceptación explícita del riesgo por escrito |

Si las señales se contradicen (README dice "prototipo" pero hay Stripe), elige el nivel más
alto de los dos y dilo: "sugiero Enterprise porque procesa pagos, aunque el README lo llama
prototipo".

## 4. Número de empleados N

| Nivel | N base | Rango razonable |
|---|---|---|
| MVP | 3 | 3–4 |
| Producción estándar | 5 | 4–6 |
| Crítico Enterprise | 7 | 6–8 |

Ajustes: +1 si el proyecto es grande (más de 50 000 líneas o tres o más lenguajes con peso),
−1 si no tiene interfaz (el rol de UX no aporta). Mínimo 3 y máximo 8: más de 8 empleados
repiten hallazgos y multiplican el coste sin mejorar la cobertura.

La composición sale de `references/roles.md`. El script propone una lista ordenada
(`suggestion.roster`); ajústala si tu lectura lo justifica (por ejemplo, cambia "Usuario
final no técnico" por "Desarrollador integrador" en una librería).

## 5. Formato de la propuesta

Usa exactamente esta estructura. Es lo único que el usuario tiene que leer antes de decir "sí".

```
corpQA · Propuesta de configuración

PROYECTO   <nombre> — <objetivo en una frase>
STACK      <lenguajes y frameworks principales>
USUARIOS   <quién lo usa de verdad y en qué condiciones>
ALCANCE    <funciones existentes, en una línea; es la frontera de la auditoría>
RIESGO     <superficie: auth · pagos · datos personales · API pública · …>
VALIDACIÓN <comandos detectados>  (<los que no estén instalados, marcados>)
⚠ AVISOS   <solo si hay secretos versionados u otro riesgo inmediato>

1. NIVEL   <MVP | Producción estándar | Crítico Enterprise>
           porque <motivo concreto>

2. EQUIPO  N = <n>   (~<coste estimado> tokens por ronda)
   E1  <rol> · <nivel técnico> · prioriza <x>
   E2  …
   Contrapesos: E1↔E4 (<tensión>), E2↔E5 (<tensión>)

3. INFORMES en .corpqa/ — añadir .corpqa/ a .gitignore: sí (recomendado: contendrá
   vulnerabilidades sin corregir)

¿Arranco? Responde "sí", o ajusta lo que quieras: "nivel enterprise", "N=6",
"cambia E5 por un SRE", "no toques .gitignore".
```

Coste estimado por ronda: unos 40 000 tokens por empleado en un repo pequeño (menos de
10 000 líneas) y hasta 80 000 en uno grande, más unos 30 000 de consolidación.

**Termina el turno.** No crees `CORPQA_STATE.md` ni ejecutes nada más hasta el "sí".

## 6. Tras el "sí"

1. Crea `.corpqa/CORPQA_STATE.md` desde `templates/CORPQA_STATE.md` con: configuración,
   objetivo y alcance congelados, plantilla de empleados (las fichas completas de
   `roles.md`, personalizadas), comandos de validación, estado `P1_RONDA` y ronda 1.
2. Si se aprobó, añade `.corpqa/` a `.gitignore` (créalo si no existe).
3. **Línea base:** ejecuta los comandos de validación detectados que estén instalados, sin
   cambiar nada, y anota en el estado qué pasa y qué falla. Sin línea base, DevSecOps no
   puede distinguir una regresión suya de un fallo previo. Si un comando tarda más de unos
   minutos, ejecútalo en segundo plano y sigue.
4. Comprueba con `python "$HOME/.claude/skills/corpqa/scripts/corpqa_check.py" state .corpqa/CORPQA_STATE.md` que el archivo
   es válido.
5. Una línea al usuario ("Configuración guardada; lanzo la Ronda 1 con N empleados") y pasa a
   P1 sin esperar.
