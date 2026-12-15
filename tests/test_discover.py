"""Tests de scripts/discover.py: detección de stack, superficie de riesgo y sugerencia."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "corpqa" / "scripts"))
import discover  # noqa: E402


def make_tree(root: Path, files: dict[str, str]) -> None:
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


class DiscoverTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_sveltekit_store_with_stripe_is_enterprise(self) -> None:
        make_tree(self.root, {
            "package.json": json.dumps({
                "name": "tienda", "description": "Tienda online", "version": "1.2.0",
                "dependencies": {"@sveltejs/kit": "2", "svelte": "5", "stripe": "17", "drizzle-orm": "1"},
                "scripts": {"build": "vite build", "check": "svelte-check", "lint": "eslint .", "test": "vitest"},
            }),
            "pnpm-lock.yaml": "",
            "src/routes/+page.svelte": "<h1>Hola</h1>\n",
            "src/lib/server/billing.ts": "export const x = 1;\n",
            "README.md": "# Tienda\n\nTienda online para artesanos con pagos.\n",
        })
        result = discover.discover(self.root)
        self.assertIn("SvelteKit", result["stack"]["frameworks"])
        self.assertEqual(result["surface"]["payments"], ["stripe"])
        self.assertIn("drizzle-orm", result["surface"]["database"])
        self.assertIn("src/lib/server/billing.ts", result["surface"]["sensitive_data"])
        self.assertTrue(result["surface"]["ui"])
        self.assertEqual(result["suggestion"]["level"], "Crítico Enterprise")
        self.assertEqual(result["suggestion"]["employees"], 7)
        self.assertEqual(result["suggestion"]["roster"][0], "appsec")
        cmds = [c["cmd"] for c in result["validation"]["build"] + result["validation"]["test"]]
        self.assertIn("pnpm run build", cmds)
        self.assertIn("pnpm test", cmds)
        self.assertIn("src/routes/", result["entry_points"])

    def test_rust_cli_without_ui_drops_ux_and_uses_integrator(self) -> None:
        make_tree(self.root, {
            "Cargo.toml": '[package]\nname = "herramienta"\nversion = "1.0.0"\ndescription = "CLI"\n\n[dependencies]\nclap = "4"\n',
            "src/main.rs": "fn main() {}\n" * 4000,
            "tests/cli.rs": "#[test] fn t() {}\n",
            ".github/workflows/ci.yml": "on: push\n",
        })
        result = discover.discover(self.root)
        suggestion = result["suggestion"]
        self.assertEqual(suggestion["level"], "Producción estándar")
        self.assertEqual(suggestion["employees"], 4)
        self.assertIn("integrador", suggestion["roster"])
        self.assertNotIn("ux-a11y", suggestion["roster"])
        self.assertNotIn("usuario-final", suggestion["roster"])
        self.assertIn("src/main.rs", result["entry_points"])
        lint = [c["cmd"] for c in result["validation"]["lint"]]
        self.assertIn("cargo clippy -- -D warnings", lint)

    def test_prototype_readme_gives_mvp_with_three(self) -> None:
        make_tree(self.root, {
            "index.html": "<html></html>\n",
            "app.js": "console.log(1);\n",
            "README.md": "# Juego\n\nPrototipo de juego para una hackathon.\n",
        })
        suggestion = discover.discover(self.root)["suggestion"]
        self.assertEqual(suggestion["level"], "MVP")
        self.assertEqual(suggestion["employees"], 3)
        self.assertEqual(suggestion["roster"], ["appsec", "qa-funcional", "usuario-final"])

    def test_prototype_with_payments_still_enterprise(self) -> None:
        make_tree(self.root, {
            "package.json": json.dumps({"dependencies": {"stripe": "1", "react": "19"}}),
            "README.md": "# Demo\n\nPrototipo rápido.\n",
        })
        suggestion = discover.discover(self.root)["suggestion"]
        self.assertEqual(suggestion["level"], "Crítico Enterprise")
        self.assertTrue(any("prototipo" in r for r in suggestion["reasons"]))

    def test_hygiene_flags_env_and_keys_and_ignores_node_modules(self) -> None:
        make_tree(self.root, {
            ".env": "SECRET=1\n",
            "certs/server.key": "x\n",
            "node_modules/lib/index.js": "x\n" * 100000,
            "src/classnames.ts": "export {}\n",
            "src/healthcheck.ts": "export {}\n",
        })
        result = discover.discover(self.root)
        self.assertEqual(result["hygiene"]["env_committed"], [".env"])
        self.assertEqual(result["hygiene"]["private_keys"], ["certs/server.key"])
        self.assertLess(result["stack"]["code_loc"], 100)
        # Los nombres que contienen 'ssn' o 'health' por casualidad no son datos sensibles.
        self.assertEqual(result["surface"]["sensitive_data"], [])

    def test_name_tokens_split_camel_and_snake(self) -> None:
        self.assertEqual(discover.name_tokens("src/PatientRecords_v2.ts"), ["patient", "records", "v"])
        self.assertTrue(discover.has_token_prefix("app/tenant-settings.tsx", discover.TENANT_PREFIXES))

    def test_small_public_server_is_not_mvp(self) -> None:
        make_tree(self.root, {
            "package.json": json.dumps({"dependencies": {"next": "15", "react": "19"}}),
            "src/app/page.tsx": "export default function Page() { return null }\n",
        })
        suggestion = discover.discover(self.root)["suggestion"]
        self.assertEqual(suggestion["level"], "Producción estándar")

    def test_no_code_flag(self) -> None:
        make_tree(self.root, {"README.md": "# Notas\n", "docs/a.md": "x\n"})
        self.assertTrue(discover.discover(self.root)["no_code"])

    def test_main_rejects_missing_dir(self) -> None:
        self.assertEqual(discover.main([str(self.root / "no-existe")]), 2)

    def test_n_is_clamped(self) -> None:
        facts = {
            "loc": 200_000, "languages": {"Rust": 90_000, "TypeScript": 80_000, "Python": 30_000},
            "has_ui": True, "has_server": True, "readme_text": "", "version": "",
            "has_tests": True, "has_ci": True,
            "surface": {"payments": ["stripe"], "auth": ["jose"], "sensitive_data": ["x"], "database": ["sqlx"]},
        }
        suggestion = discover.suggest(facts)
        self.assertEqual(suggestion["employees"], 8)
        self.assertEqual(len(suggestion["roster"]), 8)
        self.assertIn("privacidad", suggestion["roster"])
        self.assertIn("pentester", suggestion["roster"])


if __name__ == "__main__":
    unittest.main()
