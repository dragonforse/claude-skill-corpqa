"""Coherencia del repositorio: el agente y la referencia del empleado no deben divergir."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "corpqa"


class RepoTests(unittest.TestCase):
    def test_agent_body_matches_reference(self) -> None:
        # Sin el agente instalado, la skill usa references/empleado.md como encargo:
        # ambos deben decir exactamente lo mismo.
        agent = (ROOT / "agents" / "corpqa-empleado.md").read_text(encoding="utf-8")
        body = re.sub(r"\A---\n.*?\n---\n", "", agent, count=1, flags=re.S)
        reference = (SKILL / "references" / "empleado.md").read_text(encoding="utf-8")
        self.assertEqual(body, reference)

    def test_skill_frontmatter(self) -> None:
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        match = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
        self.assertIsNotNone(match)
        front = match.group(1)
        self.assertRegex(front, r"(?m)^name: corpqa$")
        description = re.search(r"(?m)^description: (.+)$", front).group(1)
        self.assertLessEqual(len(description), 1024)

    def test_every_referenced_file_exists(self) -> None:
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for ref in set(re.findall(r"`((?:references|templates|scripts)/[\w./-]+\.(?:md|py))`", text)):
            self.assertTrue((SKILL / ref).is_file(), ref)


if __name__ == "__main__":
    unittest.main()
