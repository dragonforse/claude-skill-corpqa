#!/usr/bin/env python3
"""Escaneo rápido de un repositorio para la fase F0 de corpQA.

Solo lectura y solo biblioteca estándar. Produce un JSON con el contexto del proyecto,
la superficie de riesgo, los comandos de validación disponibles y una sugerencia de nivel
de exigencia, número de empleados y plantilla de roles.

Uso:
    python discover.py [ruta] [--out archivo.json]

Códigos de salida: 0 correcto, 2 la ruta no existe o no es un directorio.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tomllib
from pathlib import Path
from typing import Any

IGNORED_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "target", "dist", "build", "out", ".next",
    ".nuxt", ".svelte-kit", ".astro", "__pycache__", ".venv", "venv", "env", ".tox",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", ".corpqa", "vendor", ".idea", ".vscode",
    "coverage", ".turbo", ".cache", "bin", "obj", ".dart_tool", "Pods", ".gradle",
    "DerivedData", ".terraform",
}
# Un monorepo enorme no debe bloquear F0: el escaneo es una estimación, no un inventario.
MAX_FILES = 25_000
MAX_BYTES_PER_FILE = 2_000_000

LANG_BY_EXT = {
    ".rs": "Rust", ".ts": "TypeScript", ".tsx": "TypeScript", ".mts": "TypeScript",
    ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".svelte": "Svelte", ".vue": "Vue", ".astro": "Astro", ".py": "Python", ".go": "Go",
    ".dart": "Dart", ".kt": "Kotlin", ".kts": "Kotlin", ".swift": "Swift", ".java": "Java",
    ".cs": "C#", ".php": "PHP", ".rb": "Ruby", ".html": "HTML", ".htm": "HTML",
    ".css": "CSS", ".scss": "CSS", ".sass": "CSS", ".less": "CSS", ".sql": "SQL",
    ".c": "C", ".h": "C", ".cpp": "C++", ".cc": "C++", ".hpp": "C++", ".ex": "Elixir",
    ".exs": "Elixir", ".lua": "Lua", ".sh": "Shell", ".ps1": "PowerShell",
}
MARKUP_LANGS = {"HTML", "CSS", "SQL", "Shell", "PowerShell"}

FRAMEWORKS = {
    "react": "React", "next": "Next.js", "svelte": "Svelte", "@sveltejs/kit": "SvelteKit",
    "vue": "Vue", "nuxt": "Nuxt", "astro": "Astro", "solid-js": "SolidJS",
    "@angular/core": "Angular", "express": "Express", "fastify": "Fastify",
    "@nestjs/core": "NestJS", "hono": "Hono", "koa": "Koa", "electron": "Electron",
    "@tauri-apps/api": "Tauri", "htmx.org": "htmx", "react-native": "React Native",
    "expo": "Expo", "axum": "Axum", "actix-web": "Actix Web", "rocket": "Rocket",
    "eframe": "egui", "egui": "egui", "tauri": "Tauri", "macroquad": "macroquad",
    "bevy": "Bevy", "tokio": "Tokio", "django": "Django", "flask": "Flask",
    "fastapi": "FastAPI", "streamlit": "Streamlit", "github.com/gin-gonic/gin": "Gin",
    "github.com/labstack/echo/v4": "Echo", "github.com/gofiber/fiber/v2": "Fiber",
    "flutter": "Flutter", "laravel/framework": "Laravel", "rails": "Rails",
}
UI_FRAMEWORKS = {
    "React", "Next.js", "Svelte", "SvelteKit", "Vue", "Nuxt", "Astro", "SolidJS", "Angular",
    "Electron", "Tauri", "htmx", "React Native", "Expo", "egui", "macroquad", "Bevy",
    "Flutter", "Streamlit", "Django", "Rails", "Laravel",
}
SERVER_FRAMEWORKS = {
    "Express", "Fastify", "NestJS", "Hono", "Koa", "Axum", "Actix Web", "Rocket", "Django",
    "Flask", "FastAPI", "Gin", "Echo", "Fiber", "Laravel", "Rails", "Next.js", "Nuxt",
    "SvelteKit",
}

# Dependencias que delatan superficie de riesgo. Se comparan en minúsculas y por subcadena
# solo cuando la clave termina en "*"; si no, coincidencia exacta del nombre.
SURFACE_DEPS = {
    "auth": [
        "jsonwebtoken", "jose", "passport", "next-auth", "@auth/core", "bcrypt", "bcryptjs",
        "argon2", "lucia", "@clerk/*", "@supabase/supabase-js", "firebase", "firebase-admin",
        "oauth*", "openid-client", "flask-login", "django-allauth", "pyjwt", "authlib",
        "python-jose", "tower-sessions", "axum-login", "oauth2", "github.com/golang-jwt/jwt/v5",
        "devise", "keycloak*", "@azure/msal*",
    ],
    "payments": [
        "stripe", "@stripe/*", "paypal*", "@paypal/*", "braintree", "mercadopago", "square",
        "@adyen/*", "razorpay", "async-stripe", "github.com/stripe/stripe-go*", "pay",
    ],
    "database": [
        "prisma", "@prisma/client", "drizzle-orm", "typeorm", "sequelize", "mongoose",
        "mongodb", "pg", "postgres", "mysql2", "sqlite3", "better-sqlite3", "knex", "redis",
        "ioredis", "sqlx", "diesel", "rusqlite", "sea-orm", "sqlalchemy", "psycopg",
        "psycopg2", "psycopg2-binary", "asyncpg", "pymongo", "peewee", "gorm.io/gorm",
        "github.com/jackc/pgx/v5", "sqflite", "drift", "hive", "isar",
    ],
    "uploads": [
        "multer", "formidable", "busboy", "uploadthing", "@uploadthing/*", "python-multipart",
        "axum-typed-multipart", "multer-s3", "@aws-sdk/client-s3", "boto3",
    ],
}
# Se comparan contra los tokens de los nombres de archivo (camelCase, snake_case, kebab-case
# separados), no por subcadena: "classnames" no debe disparar "ssn".
SENSITIVE_PREFIXES = (
    "patient", "paciente", "medical", "medico", "clinic", "salud", "invoice", "factura",
    "payroll", "nomina", "kyc", "ssn", "dni", "passport", "pasaporte", "bank", "banco",
    "wallet", "billing", "cobro", "tarjeta", "insurance", "aseguradora", "prescription",
    "receta", "diagnos",
)
TENANT_PREFIXES = ("tenant", "multitenant")
REGULATED_WORDS = re.compile(r"\b(hipaa|pci[- ]?dss|gdpr|rgpd|sox|soc ?2|iso ?27001|ccpa|lopd)\b", re.I)
MVP_WORDS = re.compile(r"\b(prototype|prototipo|mvp|poc|proof of concept|demo|hackathon|experimental|wip)\b", re.I)
PROD_WORDS = re.compile(r"\b(production|producci[oó]n|enterprise|customers|clientes|sla)\b", re.I)


def read_text(path: Path, limit: int = MAX_BYTES_PER_FILE) -> str:
    """Lee texto tolerando codificaciones rotas; devuelve "" si no se puede leer."""
    try:
        with path.open("rb") as fh:
            return fh.read(limit).decode("utf-8", errors="replace")
    except OSError:
        return ""


def walk(root: Path) -> tuple[list[Path], bool]:
    """Recorre el árbol podando directorios pesados. Devuelve (archivos, truncado)."""
    files: list[Path] = []
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            entries = sorted(current.iterdir(), key=lambda p: p.name)
        except OSError:
            continue
        for entry in entries:
            if entry.is_symlink():
                continue  # evita ciclos y salir del repo
            if entry.is_dir():
                if entry.name not in IGNORED_DIRS:
                    stack.append(entry)
            elif entry.is_file():
                files.append(entry)
                if len(files) >= MAX_FILES:
                    return files, True
    return files, False


def count_lines(path: Path) -> int:
    try:
        with path.open("rb") as fh:
            return fh.read(MAX_BYTES_PER_FILE).count(b"\n")
    except OSError:
        return 0


def load_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(read_text(path))
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def load_toml(path: Path) -> dict[str, Any]:
    try:
        return tomllib.loads(read_text(path))
    except tomllib.TOMLDecodeError:
        return {}


def parse_manifests(root: Path) -> dict[str, Any]:
    """Extrae nombre, descripción, dependencias, scripts y binarios de los manifiestos."""
    info: dict[str, Any] = {"manifests": [], "deps": set(), "scripts": {}, "name": "",
                            "description": "", "version": "", "bins": []}

    def take(name: Any, desc: Any, version: Any) -> None:
        if not info["name"] and isinstance(name, str):
            info["name"] = name
        if not info["description"] and isinstance(desc, str):
            info["description"] = desc
        if not info["version"] and isinstance(version, str):
            info["version"] = version

    pkg = root / "package.json"
    if pkg.is_file():
        data = load_json(pkg)
        info["manifests"].append("package.json")
        take(data.get("name"), data.get("description"), data.get("version"))
        for key in ("dependencies", "devDependencies", "peerDependencies"):
            section = data.get(key)
            if isinstance(section, dict):
                info["deps"].update(k.lower() for k in section)
        if isinstance(data.get("scripts"), dict):
            info["scripts"] = {k: str(v) for k, v in data["scripts"].items()}
        bin_field = data.get("bin")
        if isinstance(bin_field, str):
            info["bins"].append(bin_field)
        elif isinstance(bin_field, dict):
            info["bins"].extend(str(v) for v in bin_field.values())
        if isinstance(data.get("main"), str):
            info["bins"].append(data["main"])

    cargo_files = [root / "Cargo.toml", root / "src-tauri" / "Cargo.toml"]
    for cargo in cargo_files:
        if cargo.is_file():
            data = load_toml(cargo)
            info["manifests"].append(str(cargo.relative_to(root)).replace("\\", "/"))
            package = data.get("package", {}) if isinstance(data.get("package"), dict) else {}
            take(package.get("name"), package.get("description"), package.get("version"))
            for key in ("dependencies", "dev-dependencies"):
                section = data.get(key)
                if isinstance(section, dict):
                    info["deps"].update(k.lower() for k in section)
            workspace = data.get("workspace")
            if isinstance(workspace, dict) and isinstance(workspace.get("dependencies"), dict):
                info["deps"].update(k.lower() for k in workspace["dependencies"])

    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        data = load_toml(pyproject)
        info["manifests"].append("pyproject.toml")
        project = data.get("project", {}) if isinstance(data.get("project"), dict) else {}
        take(project.get("name"), project.get("description"), project.get("version"))
        for dep in project.get("dependencies", []) or []:
            if isinstance(dep, str):
                info["deps"].add(re.split(r"[\s<>=!~\[;]", dep.strip(), maxsplit=1)[0].lower())
        poetry = data.get("tool", {}).get("poetry", {}) if isinstance(data.get("tool"), dict) else {}
        if isinstance(poetry, dict):
            take(poetry.get("name"), poetry.get("description"), poetry.get("version"))
            if isinstance(poetry.get("dependencies"), dict):
                info["deps"].update(k.lower() for k in poetry["dependencies"])

    for req in ("requirements.txt", "requirements-dev.txt"):
        path = root / req
        if path.is_file():
            info["manifests"].append(req)
            for line in read_text(path).splitlines():
                line = line.strip()
                if line and not line.startswith(("#", "-")):
                    info["deps"].add(re.split(r"[\s<>=!~\[;]", line, maxsplit=1)[0].lower())

    gomod = root / "go.mod"
    if gomod.is_file():
        info["manifests"].append("go.mod")
        text = read_text(gomod)
        match = re.search(r"^module\s+(\S+)", text, re.M)
        if match:
            take(match.group(1).rsplit("/", 1)[-1], None, None)
        info["deps"].update(m.lower() for m in re.findall(r"^\s*([\w./-]+\.[\w./-]+)\s+v[\d.]", text, re.M))

    pubspec = root / "pubspec.yaml"
    if pubspec.is_file():
        info["manifests"].append("pubspec.yaml")
        text = read_text(pubspec)
        name = re.search(r"^name:\s*(\S+)", text, re.M)
        desc = re.search(r"^description:\s*(.+)$", text, re.M)
        take(name.group(1) if name else None, desc.group(1).strip() if desc else None, None)
        # Claves de primer nivel bajo dependencies/dev_dependencies (indentación de 2).
        in_deps = False
        for line in text.splitlines():
            if re.match(r"^(dependencies|dev_dependencies):", line):
                in_deps = True
                continue
            if in_deps and re.match(r"^\S", line):
                in_deps = False
            if in_deps:
                dep = re.match(r"^  ([A-Za-z_][\w]*):", line)
                if dep:
                    info["deps"].add(dep.group(1).lower())

    composer = root / "composer.json"
    if composer.is_file():
        data = load_json(composer)
        info["manifests"].append("composer.json")
        take(data.get("name"), data.get("description"), data.get("version"))
        for key in ("require", "require-dev"):
            if isinstance(data.get(key), dict):
                info["deps"].update(k.lower() for k in data[key])

    gemfile = root / "Gemfile"
    if gemfile.is_file():
        info["manifests"].append("Gemfile")
        info["deps"].update(m.lower() for m in re.findall(r"^\s*gem\s+['\"]([\w-]+)['\"]", read_text(gemfile), re.M))

    for csproj in sorted(root.glob("*.csproj")) + sorted(root.glob("*/*.csproj")):
        info["manifests"].append(str(csproj.relative_to(root)).replace("\\", "/"))
        info["deps"].update(m.lower() for m in re.findall(r'PackageReference\s+Include="([^"]+)"', read_text(csproj)))

    if (root / "pom.xml").is_file():
        info["manifests"].append("pom.xml")
        info["deps"].update(m.lower() for m in re.findall(r"<artifactId>([^<]+)</artifactId>", read_text(root / "pom.xml")))

    return info


def name_tokens(path: str) -> list[str]:
    """Separa un nombre de archivo en palabras: 'PatientRecords_v2' -> patient, records, v."""
    stem = Path(path).stem
    return [t.lower() for t in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])", stem)]


def has_token_prefix(path: str, prefixes: tuple[str, ...]) -> bool:
    return any(token.startswith(prefixes) for token in name_tokens(path))


def match_deps(deps: set[str], patterns: list[str]) -> list[str]:
    hits = set()
    for pattern in patterns:
        if pattern.endswith("*"):
            prefix = pattern[:-1]
            hits.update(d for d in deps if d.startswith(prefix))
        elif pattern in deps:
            hits.add(pattern)
    return sorted(hits)


def readme_info(root: Path) -> dict[str, str]:
    for name in ("README.md", "README.MD", "Readme.md", "readme.md", "README.rst", "README.txt", "README"):
        path = root / name
        if path.is_file():
            text = read_text(path, 200_000)
            title = ""
            match = re.search(r"^#\s+(.+)$", text, re.M)
            if match:
                title = match.group(1).strip()
            paragraph = ""
            for block in re.split(r"\n\s*\n", text):
                block = block.strip()
                if block and not block.startswith(("#", "!", "[", "<", "```", "|", "-", "*", ">")):
                    paragraph = re.sub(r"\s+", " ", block)[:400]
                    break
            return {"file": name, "title": title, "summary": paragraph, "text": text}
    return {"file": "", "title": "", "summary": "", "text": ""}


def detect_entry_points(root: Path, rel_files: list[str], bins: list[str], scripts: dict[str, str]) -> list[str]:
    candidates = [
        "src/main.rs", "src/lib.rs", "src-tauri/src/main.rs", "src-tauri/src/lib.rs",
        "main.go", "manage.py", "app.py", "main.py", "wsgi.py", "asgi.py", "lib/main.dart",
        "index.html", "src/index.html", "src/main.ts", "src/main.tsx", "src/main.js",
        "src/index.ts", "src/index.tsx", "src/index.js", "src/App.svelte", "src/App.tsx",
        "src/App.vue", "server.js", "server.ts", "index.js", "index.ts", "Program.cs",
    ]
    present = set(rel_files)
    found = [c for c in candidates if c in present]
    found += [f for f in rel_files if re.fullmatch(r"cmd/[^/]+/main\.go", f)]
    found += [f for f in rel_files if re.fullmatch(r"src/bin/[^/]+\.rs", f)]
    for directory in ("src/routes", "app", "pages", "src/app", "src/pages", "routes", "api"):
        if any(f.startswith(directory + "/") for f in rel_files):
            found.append(directory + "/")
    found += [b for b in bins if b not in found]
    for key in ("start", "dev", "serve"):
        if key in scripts:
            found.append(f"npm script '{key}': {scripts[key]}")
    seen: list[str] = []
    for item in found:
        if item not in seen:
            seen.append(item)
    return seen[:15]


def package_manager(root: Path) -> str:
    if (root / "pnpm-lock.yaml").is_file():
        return "pnpm"
    if (root / "yarn.lock").is_file():
        return "yarn"
    if (root / "bun.lockb").is_file() or (root / "bun.lock").is_file():
        return "bun"
    return "npm"


def detect_validation(root: Path, info: dict[str, Any], rel_files: list[str], langs: dict[str, int]) -> dict[str, list[dict[str, Any]]]:
    """Comandos de validación que el proyecto ya define o que su toolchain ofrece."""
    commands: dict[str, list[dict[str, Any]]] = {"build": [], "typecheck": [], "lint": [], "test": [], "audit": []}

    def add(kind: str, cmd: str, tool: str) -> None:
        commands[kind].append({"cmd": cmd, "installed": shutil.which(tool) is not None})

    scripts: dict[str, str] = info["scripts"]
    if "package.json" in info["manifests"]:
        pm = package_manager(root)
        run = f"{pm} run" if pm != "npm" else "npm run"
        for name in scripts:
            if name == "build":
                add("build", f"{run} build", pm)
            elif name in ("typecheck", "type-check", "check", "check-types", "tsc"):
                add("typecheck", f"{run} {name}", pm)
            elif name in ("lint", "eslint"):
                add("lint", f"{run} {name}", pm)
            elif name == "test" and "no test specified" not in scripts[name]:
                add("test", f"{pm} test", pm)
        if not commands["typecheck"] and (root / "tsconfig.json").is_file():
            add("typecheck", "npx tsc --noEmit", "npx")
        add("audit", f"{pm} audit" if pm in ("npm", "pnpm", "yarn") else "npm audit", pm)

    if any(m.endswith("Cargo.toml") for m in info["manifests"]):
        add("build", "cargo build", "cargo")
        add("lint", "cargo clippy -- -D warnings", "cargo")
        add("lint", "cargo fmt --check", "cargo")
        add("test", "cargo test", "cargo")
        add("audit", "cargo audit", "cargo-audit")

    if "Python" in langs:
        has_tests = any(re.search(r"(^|/)(tests?/|test_[^/]+\.py$|[^/]+_test\.py$)", f) for f in rel_files)
        if "pytest" in info["deps"] or has_tests:
            add("test", "python -m pytest", "python")
        pyproject = read_text(root / "pyproject.toml") if (root / "pyproject.toml").is_file() else ""
        if "ruff" in info["deps"] or "[tool.ruff" in pyproject or (root / "ruff.toml").is_file():
            add("lint", "ruff check .", "ruff")
        if "mypy" in info["deps"] or "[tool.mypy" in pyproject or (root / "mypy.ini").is_file():
            add("typecheck", "mypy .", "mypy")
        add("audit", "pip-audit", "pip-audit")

    if "go.mod" in info["manifests"]:
        add("build", "go build ./...", "go")
        add("lint", "go vet ./...", "go")
        add("test", "go test ./...", "go")
        add("audit", "govulncheck ./...", "govulncheck")

    if "pubspec.yaml" in info["manifests"]:
        tool = "flutter" if "flutter" in info["deps"] else "dart"
        add("lint", f"{tool} analyze", tool)
        add("test", f"{tool} test", tool)

    if any(m.endswith(".csproj") for m in info["manifests"]):
        add("build", "dotnet build", "dotnet")
        add("test", "dotnet test", "dotnet")
        add("audit", "dotnet list package --vulnerable", "dotnet")

    # Detector de secretos local (sin red); útil para cualquier stack.
    commands["audit"].append({"cmd": "gitleaks dir . --redact", "installed": shutil.which("gitleaks") is not None})
    return commands


def size_points(loc: int) -> int:
    for limit, points in ((2_000, 0), (10_000, 1), (50_000, 2), (150_000, 3)):
        if loc < limit:
            return points
    return 4


def suggest(facts: dict[str, Any]) -> dict[str, Any]:
    """Regla de decisión de F0: nivel, N y plantilla. Determinista y explicada.

    `facts` necesita: loc, languages (dict), has_ui, has_server, surface (dict de listas o
    bools), readme_text, version, has_tests, has_ci.
    """
    surface = facts["surface"]
    reasons: list[str] = []
    readme = facts.get("readme_text", "")

    pii = bool(surface.get("sensitive_data"))
    regulated = bool(surface.get("regulated"))
    payments = bool(surface.get("payments"))
    auth = bool(surface.get("auth"))
    tenant = bool(surface.get("multi_tenant"))
    mvp_signal = bool(MVP_WORDS.search(readme))
    prod_signal = bool(PROD_WORDS.search(readme))

    if payments or regulated or pii or (auth and tenant):
        level = "Crítico Enterprise"
        if payments:
            reasons.append("procesa pagos")
        if regulated:
            reasons.append("menciona un marco regulatorio")
        if pii:
            reasons.append("maneja datos personales o sensibles")
        if auth and tenant:
            reasons.append("autenticación multi-tenant")
        if mvp_signal:
            reasons.append("el README lo llama prototipo, pero el riesgo manda")
    elif mvp_signal and not prod_signal:
        level = "MVP"
        reasons.append("el README lo presenta como prototipo o demo")
    elif (facts["loc"] < 3_000 and not facts["has_tests"] and not facts["has_ci"] and not auth
          and not facts["has_server"] and not surface.get("database")):
        # El tamaño por sí solo no rebaja el nivel: una web pública pequeña sigue siendo
        # producción. Solo lo hace si además no expone servidor ni guarda datos.
        level = "MVP"
        reasons.append("proyecto pequeño, local, sin tests, CI, servidor ni base de datos")
    else:
        level = "Producción estándar"
        reasons.append("usuarios reales sin pagos ni datos regulados")

    base = {"MVP": 3, "Producción estándar": 5, "Crítico Enterprise": 7}[level]
    n = base
    code_langs = [lang for lang, loc in facts["languages"].items() if lang not in MARKUP_LANGS and loc >= 500]
    if facts["loc"] >= 50_000 or len(code_langs) >= 3:
        n += 1
        reasons.append("tamaño o número de lenguajes por encima de la media (+1 empleado)")
    if not facts["has_ui"]:
        n -= 1
        reasons.append("sin interfaz: el rol de UX no aporta (−1 empleado)")
    n = max(3, min(8, n))

    order = ["appsec", "qa-funcional"]
    order.append("usuario-final" if facts["has_ui"] else "integrador")
    if facts["has_ui"]:
        order.append("ux-a11y")
    order += ["rendimiento", "product-manager"]
    # En Enterprise con dinero o cuentas en juego, el pentester va antes que privacidad y
    # SRE: las cadenas de ataque sobre la lógica de negocio son el riesgo más caro.
    if level == "Crítico Enterprise" and (auth or payments):
        order.append("pentester")
    if pii or regulated:
        order.append("privacidad")
    if facts["has_server"] or surface.get("database"):
        order.append("sre")
    if facts["has_ui"]:
        order.append("usuario-experto")
    for fallback in ("sre", "privacidad", "pentester"):
        if fallback not in order:
            order.append(fallback)

    return {"level": level, "employees": n, "roster": order[:n], "reasons": reasons,
            "score": size_points(facts["loc"]) + len(code_langs)}


def discover(root: Path) -> dict[str, Any]:
    files, truncated = walk(root)
    rel_files = [str(f.relative_to(root)).replace("\\", "/") for f in files]

    languages: dict[str, int] = {}
    for path in files:
        lang = LANG_BY_EXT.get(path.suffix.lower())
        if lang:
            languages[lang] = languages.get(lang, 0) + count_lines(path)
    languages = dict(sorted(languages.items(), key=lambda kv: kv[1], reverse=True))
    loc = sum(v for k, v in languages.items() if k not in MARKUP_LANGS)

    info = parse_manifests(root)
    deps: set[str] = info["deps"]
    frameworks = sorted({FRAMEWORKS[d] for d in deps if d in FRAMEWORKS})
    readme = readme_info(root)

    surface = {key: match_deps(deps, patterns) for key, patterns in SURFACE_DEPS.items()}
    sensitive_files = sorted(f for f in rel_files if has_token_prefix(f, SENSITIVE_PREFIXES))[:10]
    surface["sensitive_data"] = sensitive_files
    surface["multi_tenant"] = any(has_token_prefix(f, TENANT_PREFIXES) for f in rel_files)
    surface["regulated"] = sorted({m.group(0).upper() for m in REGULATED_WORDS.finditer(readme["text"])})

    has_ui = bool(set(frameworks) & UI_FRAMEWORKS) or any(
        f.endswith((".html", ".svelte", ".vue", ".tsx", ".jsx", ".dart")) for f in rel_files)
    has_server = bool(set(frameworks) & SERVER_FRAMEWORKS)
    surface["http_server"] = has_server
    surface["ui"] = has_ui

    has_tests = any(re.search(r"(^|/)(tests?|__tests__|spec)/|\.(test|spec)\.[jt]sx?$|_test\.(go|py)$|(^|/)test_[^/]+\.py$", f) for f in rel_files)
    has_ci = any(f.startswith((".github/workflows/", ".gitlab-ci", ".circleci/", "azure-pipelines")) for f in rel_files)
    gitignore = read_text(root / ".gitignore") if (root / ".gitignore").is_file() else ""
    env_committed = [f for f in rel_files if re.fullmatch(r"(.*/)?\.env(\.(local|production|prod|development|dev))?", f)]
    private_keys = [f for f in rel_files if re.search(r"(^|/)(id_rsa|id_ed25519)$|\.(pem|key|p12|pfx)$", f)]

    hygiene = {
        "tests": has_tests,
        "ci": has_ci,
        "docker": any(Path(f).name.lower().startswith(("dockerfile", "docker-compose", "compose.y")) for f in rel_files),
        "env_example": any(Path(f).name in (".env.example", ".env.sample", ".env.template") for f in rel_files),
        # Un .env en el árbol es un riesgo aunque esté en .gitignore si el repo no usa git.
        "env_committed": env_committed,
        "env_ignored": ".env" in gitignore,
        "private_keys": private_keys[:10],
        "corpqa_ignored": ".corpqa" in gitignore,
        "git": (root / ".git").exists(),
    }

    facts = {
        "loc": loc, "languages": languages, "has_ui": has_ui, "has_server": has_server,
        "surface": surface, "readme_text": readme["text"], "version": info["version"],
        "has_tests": has_tests, "has_ci": has_ci,
    }

    return {
        "root": str(root),
        "truncated": truncated,
        "file_count": len(files),
        "project": {
            "name": info["name"] or root.name,
            "description": info["description"],
            "version": info["version"],
            "readme": {k: v for k, v in readme.items() if k != "text"},
        },
        "stack": {"languages_loc": languages, "code_loc": loc, "manifests": info["manifests"],
                  "frameworks": frameworks, "dependency_count": len(deps)},
        "entry_points": detect_entry_points(root, rel_files, info["bins"], info["scripts"]),
        "surface": surface,
        "hygiene": hygiene,
        "validation": detect_validation(root, info, rel_files, languages),
        "corpqa_state_exists": (root / ".corpqa" / "CORPQA_STATE.md").is_file(),
        "no_code": loc == 0,
        "suggestion": suggest(facts),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Escaneo de repositorio para corpQA (F0).")
    parser.add_argument("path", nargs="?", default=".", help="raíz del proyecto (por defecto, .)")
    parser.add_argument("--out", help="escribe el JSON en este archivo además de imprimirlo")
    args = parser.parse_args(argv)

    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"error: {root} no es un directorio", file=sys.stderr)
        return 2

    result = discover(root)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
